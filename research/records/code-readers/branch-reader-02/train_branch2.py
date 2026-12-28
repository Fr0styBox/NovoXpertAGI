"""One fit (arm, seed) and its predictions. Predictions never read gold files. Loop copied from branch01."""
import json, math, random, time
import torch
from branch_reader2 import BranchReader, CLASSES, loss_of, make_batch, c2
from gen_branch2 import HERE, train_stream

BATCH, LR = 8, 1e-3
PANELS = ('near', 'far', 'novel')
torch.set_num_threads(2)


def now():
    return time.strftime('%H:%M:%SZ', time.gmtime())


def load_inputs(panel):
    return [json.loads(l) for l in open(HERE / f'eval/{panel}-inputs.jsonl', encoding='utf-8')]


def build(mode, seed):
    torch.manual_seed(seed)
    c = json.load(open(HERE / 'order_c.json'))['c'] if mode == 'D' else None
    return BranchReader(mode, c)


def train(model, seed, steps, rows, log=print, at40=None, budget=None):
    """at40(seconds per step) -> number of steps, called once, only by the first fit."""
    opt = torch.optim.AdamW(model.parameters(), lr=LR)
    rng, hist, t0, k = random.Random(seed * 7 + 1), [], time.monotonic(), 0
    model.train()
    while k < steps:
        if budget and time.monotonic() - t0 > budget:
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
        k += 1
        hist.append(dict(step=k, total=float(total), **parts, scale_grad=0.0 if g is None else float(g.norm()),
                         acc=float((out['main'].argmax(-1) == torch.tensor([CLASSES.index(r['label']) for r in rs])).float().mean()),
                         elapsed=time.monotonic() - t0))
        if k == 40 and at40:
            f, l = (sum(h['total'] for h in q) / 10 for q in (hist[:10], hist[30:]))
            log(f'{now()} G5 loss 1-10 {f:.3f} 31-40 {l:.3f}')
            if l >= f:
                return hist, 'G5 failed: loss does not fall'
            steps = at40((hist[-1]['elapsed'] - hist[4]['elapsed']) / 35)
        if k % 50 == 0:
            w = hist[-50:]
            log(f'{now()} step {k} ' + ' '.join(f"{q} {sum(h[q] for h in w)/50:.3f}" for q in ('total', 'main', 'x', 'y', 'geometry', 'acc')) + f" {hist[-1]['elapsed']:.0f}s")
    return hist, 'completed'


@torch.no_grad()
def predict(model, rows, size=16):
    model.eval()
    recs = []
    for k in range(0, len(rows), size):
        rs = rows[k:k + size]
        batch, spans, _ = make_batch(rs)
        out = model(batch, spans)
        for j, r in enumerate(rs):
            a, b = spans[j][1]
            e = out['edge'][j]
            recs.append(dict(id=r['id'], main=CLASSES[int(out['main'][j].argmax())], x=int(out['x'][j].argmax()),
                             y=int(out['y'][j].argmax()), logits=[round(v, 5) for v in out['main'][j].tolist()],
                             mass=round(float((e.sum(-1)[:, a:b] + e.sum(-2)[:, a:b]).mean()), 4)))
    return recs


def fit(mode, seed, steps, log=print, at40=None, budget=None):
    name, t0 = f'{mode}-{seed}', time.monotonic()
    out = HERE / 'runs' / name
    out.mkdir(parents=True, exist_ok=False)
    log(f'{now()} start {name}')
    model = build(mode, seed)
    hist, status = train(model, seed, steps, train_stream(steps * BATCH), log, at40, budget)
    t1 = time.monotonic()
    torch.save(model.state_dict(), out / 'model.pt')
    if status == 'completed':
        for p in PANELS:
            with open(out / f'pred-{p}.jsonl', 'w', newline='\n') as f:
                f.writelines(json.dumps(r) + '\n' for r in predict(model, load_inputs(p)))
        tr = train_stream(160)
        with open(out / 'mass-train.json', 'w') as f:       # train mass range, for amendment item 3
            json.dump([r['mass'] for r in predict(model, tr)], f)
    json.dump(dict(arm=mode, seed=seed, status=status, steps_done=len(hist), order_c=model.order_c,
                   parameters=c2.parameter_count(model), train_seconds=t1 - t0, eval_seconds=time.monotonic() - t1,
                   history=hist), open(out / 'train_log.json', 'w'))
    log(f'{now()} done {name} {status} steps {len(hist)} train {t1-t0:.0f}s eval {time.monotonic()-t1:.0f}s')
    return status
