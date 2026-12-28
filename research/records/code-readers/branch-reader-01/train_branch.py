"""One fit (arm, seed) and its predictions. Predictions never read gold files."""
import datetime, json, math, random, time
from pathlib import Path
import torch
from branch_reader import BranchReader, CLASSES, loss_of, make_batch, c2
from gen_branch import HERE, train_stream

BATCH, STEPS, LR = 8, 400, 1e-3
MAIN_PANELS, EXTRA_PANELS = ('near', 'far', 'decoy'), ('kind', 'fill')
torch.set_num_threads(2)


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%SZ')


def load_inputs(panel):
    return [json.loads(l) for l in open(HERE / f'eval/{panel}-inputs.jsonl', encoding='utf-8')]


def build(mode, seed):
    torch.manual_seed(seed)
    c = json.load(open(HERE / 'order_c.json'))['c'] if mode == 'D' else None
    return BranchReader(mode, c)


def alias_rng(seed):
    return random.Random(seed * 7 + 1)


def train(model, seed, steps, rows, log=print, deadline=None):
    opt = torch.optim.AdamW(model.parameters(), lr=LR)
    rng, hist, t0 = alias_rng(seed), [], time.monotonic()
    model.train()
    for k in range(steps):
        if deadline and now() >= deadline:
            return hist, 'interrupted'
        rs = rows[k * BATCH:(k + 1) * BATCH]
        batch, spans, _ = make_batch(rs, rng)
        out = model(batch, spans)
        total, parts = loss_of(out, batch, rs)
        if not math.isfinite(float(total)):
            return hist, 'nonfinite'
        opt.zero_grad(set_to_none=True)
        total.backward()
        g = model.substrate.world_log_scale.grad
        opt.step()
        hist.append(dict(step=k + 1, total=float(total), **parts, scale_grad=0.0 if g is None else float(g.norm()),
                         acc=float((out['main'].argmax(-1) == torch.tensor([CLASSES.index(r['label']) for r in rs])).float().mean()),
                         elapsed=time.monotonic() - t0))
        if (k + 1) % 50 == 0:
            w = hist[-50:]
            log(f"{now()} step {k+1} total {sum(h['total'] for h in w)/50:.3f} main {sum(h['main'] for h in w)/50:.3f} "
                f"x {sum(h['x'] for h in w)/50:.3f} y {sum(h['y'] for h in w)/50:.3f} acc {sum(h['acc'] for h in w)/50:.3f} {hist[-1]['elapsed']:.0f}s")
    return hist, 'completed'


@torch.no_grad()
def predict(model, rows, size=16):
    model.eval()
    recs = []
    for k in range(0, len(rows), size):
        rs = rows[k:k + size]
        batch, spans, ex = make_batch(rs)
        out = model(batch, spans)
        for j, (r, e) in enumerate(zip(rs, ex)):
            rec = dict(id=r['id'], main=CLASSES[int(out['main'][j].argmax())], x=int(out['x'][j].argmax()),
                       y=int(out['y'][j].argmax()), logits=[round(v, 5) for v in out['main'][j].tolist()])
            if model.mode == 'E' and 'else' in e.symbols:
                a, b = spans[j][1]
                t = len(e.symbols) - 1 - e.symbols[::-1].index('else')      # the real else (decoy comes first)
                ed = out['edge'][j]
                rec['edge_else'] = bool((ed[:, a:b, t] != 0).any() or (ed[:, t, a:b] != 0).any())
                rec['edge_else_worlds'] = int(((ed[:, a:b, t] != 0).any(-1) | (ed[:, t, a:b] != 0).any(-1)).sum())
            recs.append(rec)
    return recs


def fit(mode, seed, log=print, steps=STEPS, panels=MAIN_PANELS + EXTRA_PANELS, seen=True, deadline='15:20:00Z'):
    name, t0 = f'{mode}-{seed}', time.monotonic()
    out = HERE / 'runs' / name
    out.mkdir(parents=True, exist_ok=False)
    log(f'{now()} start {name}')
    model = build(mode, seed)
    hist, status = train(model, seed, steps, train_stream(steps * BATCH), log, deadline)
    t1 = time.monotonic()
    torch.save(model.state_dict(), out / 'model.pt')
    if status == 'completed':
        for p in panels:
            with open(out / f'pred-{p}.jsonl', 'w', newline='\n') as f:
                f.writelines(json.dumps(r) + '\n' for r in predict(model, load_inputs(p)))
        if seen:
            with open(out / 'pred-seen24.jsonl', 'w', newline='\n') as f:
                f.writelines(json.dumps(r) + '\n' for r in predict(model, seen_inputs()))
    json.dump(dict(arm=mode, seed=seed, status=status, steps_done=len(hist), order_c=model.order_c,
                   parameters=c2.parameter_count(model), train_seconds=t1 - t0, eval_seconds=time.monotonic() - t1,
                   history=hist), open(out / 'train_log.json', 'w'))
    log(f'{now()} done {name} {status} train {t1-t0:.0f}s eval {time.monotonic()-t1:.0f}s')
    return status


def seen_inputs():
    """Seen 24-case set, endpoints located as in probe.py (no gold read)."""
    R = []
    for r in map(json.loads, open(str(__import__('pathlib').Path(__file__).resolve().parents[0]) + '/contrast-inputs.jsonl')):
        i = r['code'].index('if ') + 3
        ln = [l.strip() for l in r['code'].splitlines()]
        act = next(l for l in ln[4:] if l not in ('pass', 'else:') and not l.startswith('return'))
        R.append(dict(id=r['id'], code=r['code'], cond=r['code'][i:r['code'].index(':', i)], act=act))
    return R
