"""One fit (arm, seed) and its predictions. Predictions never read gold files. Loop, loss and penalty weight of
branch02/train_branch2.py. New: optimiser state saved, checkpoint every 50 steps with exact resume, arm E-sup,
pointing ranks, and the trained-model locality check G3 of BR02 amendment 3."""
import json, math, random, time
import torch
from branch_reader3 import BranchReader, CLASSES, loss_of, make_batch, pointing_record, c2
from gen_branch3 import HERE, load_train
from spent import replace

BATCH, LR, STEPS = 8, 1e-3, 700
PANELS = ('near', 'inter', 'extra')
CHECK_EVERY = 50
torch.set_num_threads(2)


def now():
    return time.strftime('%H:%M:%SZ', time.gmtime())


def load_inputs(panel, groups=None):
    """groups: keep only the first n groups (budget drop order). Group ids are read from the gold file, nothing else."""
    rows = [json.loads(l) for l in open(HERE / f'eval/{panel}-inputs.jsonl', encoding='utf-8')]
    if groups is None:
        return rows
    gid = {g['id']: int(g['group'][len(panel):]) for g in map(json.loads, open(HERE / f'eval/{panel}-gold.jsonl', encoding='utf-8'))}
    return [r for r in rows if gid[r['id']] < groups]


def split_name(run):
    """'E-sup-23401' -> ('E-sup', 23401)"""
    arm, seed = run.rsplit('-', 1)
    assert arm in ('E', 'D', 'E-sup')
    return arm, int(seed)


def build(arm, seed):
    torch.manual_seed(seed)
    c = json.load(open(HERE / 'order_c.json'))['c'] if arm == 'D' else None
    return BranchReader('E' if arm == 'E-sup' else arm, c)


def save(obj, path):
    tmp = path.with_suffix('.tmp')
    torch.save(obj, tmp)
    replace(tmp, path, must=False)              # a missed checkpoint only makes a resume longer


def train(model, arm, seed, steps, rows, log=print, budget=None, tick=lambda: None, ckpt=None):
    opt = torch.optim.AdamW(model.parameters(), lr=LR)
    rng, hist, k, before = random.Random(seed * 7 + 1), [], 0, 0.0
    if ckpt and ckpt.exists():
        s = torch.load(ckpt, weights_only=False)
        model.load_state_dict(s['model']); opt.load_state_dict(s['opt']); rng.setstate(s['rng']); torch.set_rng_state(s['torch_rng'])
        hist, k, before = s['hist'], len(s['hist']), s['hist'][-1]['elapsed']
        log(f'{now()} resumed at step {k}')
    t0 = time.monotonic()
    model.train()

    def keep():
        if ckpt and hist:
            save(dict(model=model.state_dict(), opt=opt.state_dict(), rng=rng.getstate(), torch_rng=torch.get_rng_state(), hist=hist), ckpt)
            try:
                (ckpt.parent / 'progress.json').write_text(json.dumps(dict(steps=k)))  # read by run_all3 for the remaining time
            except PermissionError:
                pass
    while k < steps:
        if budget is not None and time.monotonic() - t0 > budget:
            keep()
            return hist, 'out of budget'
        rs = rows[k * BATCH:(k + 1) * BATCH]
        batch, spans, ex = make_batch(rs, rng)
        out = model(batch, spans)
        total, parts = loss_of(out, batch, rs, spans, ex, arm == 'E-sup')
        if not math.isfinite(float(total)):
            return hist, 'nonfinite'
        opt.zero_grad(set_to_none=True)
        total.backward()
        g = model.substrate.world_log_scale.grad
        opt.step()
        k += 1
        hist.append(dict(step=k, total=float(total), **parts, scale_grad=0.0 if g is None else float(g.norm()),
                         acc=float((out['main'].argmax(-1) == torch.tensor([CLASSES.index(r['label']) for r in rs])).float().mean()),
                         elapsed=before + time.monotonic() - t0))
        if k % 5 == 0:
            tick()
        if k % CHECK_EVERY == 0:
            keep()
            w = hist[-50:]
            log(f'{now()} step {k} ' + ' '.join(f"{q} {sum(h[q] for h in w)/len(w):.3f}" for q in parts | dict(total=0, acc=0)) + f" {hist[-1]['elapsed']:.0f}s")
    return hist, 'completed'


@torch.no_grad()
def predict(model, rows, size=16, tick=lambda: None):
    model.eval()
    recs = []
    for k in range(0, len(rows), size):
        rs = rows[k:k + size]
        batch, spans, ex = make_batch(rs)
        out = model(batch, spans)
        for j, r in enumerate(rs):
            a, b = spans[j][1]
            e = out['edge'][j]
            recs.append(dict(id=r['id'], main=CLASSES[int(out['main'][j].argmax())], x=int(out['x'][j].argmax()),
                             y=int(out['y'][j].argmax()), logits=[round(v, 5) for v in out['main'][j].tolist()],
                             mass=round(float((e.sum(-1)[:, a:b] + e.sum(-2)[:, a:b]).mean()), 4),
                             pointing=pointing_record(e, r, ex[j], spans[j][1])))
        tick()
    return recs


@torch.no_grad()
def locality(model, rows, probes=22):
    """G3: edges set to zero, one-token edits. Largest change of the pooled update state outside and inside the +-3 window."""
    model.eval()
    mode, model.mode = model.mode, 'N'
    rg, far, near, n = random.Random(3), 0.0, 0.0, 0
    for r in rows:
        b, sp, ex = make_batch([r])
        a, z = sp[0][1]
        ts = sorted(set(rg.sample(range(len(ex[0].ids)), probes)) | {a - 3, a - 1, z, z + 2} | {a - 4, z + 3})
        big = {k: v.repeat(len(ts), *[1] * (v.dim() - 1)) for k, v in b.items() if torch.is_tensor(v)}
        for q, t in enumerate(ts):
            big['tokens'][q, t] = rg.choice([i for i in range(2, len(c2.VOCAB)) if i != int(b['tokens'][0, t])])
            big['fibre'][q, t] = torch.tensor(c2.identity_fibre(f'[alias_{rg.randrange(10**5)}]'))
        d = (model({**b, **big}, sp * len(ts))['py'] - model(b, sp)['py']).abs().amax(-1).tolist()
        for t, v in zip(ts, d):
            if t < a - 3 or t > z + 2:
                far, n = max(far, v), n + 1
            else:
                near = max(near, v)
    model.mode = mode
    return dict(passed=far < 1e-5 < near, max_change_outside=far, max_change_inside=near, probes=n)


def fit(run, log=print, budget=None, tick=lambda: None, groups=None, steps=STEPS):
    """Returns the status. A folder without train_log.json is an interrupted fit and is resumed from its checkpoint."""
    arm, seed = split_name(run)
    t0, out = time.monotonic(), HERE / 'runs' / run
    out.mkdir(parents=True, exist_ok=True)
    assert not (out / 'train_log.json').exists(), f'{run} is already finished'
    log(f'{now()} start {run}')
    model, rows = build(arm, seed), load_train()
    hist, status = train(model, arm, seed, steps, rows, log, budget, tick, out / 'state.pt')
    t1 = time.monotonic()
    if status == 'out of budget':
        log(f'{now()} {run} {status} at step {len(hist)}')
        return status
    torch.save(model.state_dict(), out / 'model.pt')
    g3 = None
    if status == 'completed':
        for p in PANELS:
            recs = predict(model, load_inputs(p, None if p == 'near' else groups), tick=tick)
            with open(out / f'pred-{p}.jsonl', 'w', newline='\n') as f:
                f.writelines(json.dumps(r) + '\n' for r in recs)
        with open(out / 'mass-train.json', 'w') as f:
            json.dump([r['mass'] for r in predict(model, rows[:80], tick=tick)], f)
        g3 = locality(model, load_inputs('inter')[:2] + load_inputs('extra')[:2])
    json.dump(dict(run=run, arm=arm, seed=seed, status=status, steps_done=len(hist), order_c=model.order_c, trained_G3=g3,
                   parameters=c2.parameter_count(model), train_seconds=hist[-1]['elapsed'] if hist else 0,
                   eval_seconds=time.monotonic() - t1, history=hist), open(out / 'train_log.json', 'w'))
    log(f'{now()} done {run} {status} steps {len(hist)} this call {time.monotonic()-t0:.0f}s eval {time.monotonic()-t1:.0f}s')
    return status
