"""G1-G4 and C1. G5 lives inside the first fit. No training."""
import random, time
from collections import Counter, defaultdict
import numpy as np, torch
from gen_branch2 import *
from train_branch2 import *
from lock import compute_lock

def full(p):
    gold = {g['id']: g for g in map(json.loads, open(HERE / f'eval/{p}-gold.jsonl'))}
    return [{**r, **gold[r['id']]} for r in load_inputs(p)]

def target_markers(r, e):
    """token index of the target `if` and of its own `else` (matching indent)"""
    (a, b), _ = token_spans(r, e)
    depth, t, sy = 0, b, e.symbols
    while True:
        t += 1
        depth += (sy[t] == '<INDENT>') - (sy[t] == '<DEDENT>')
        if sy[t] == 'else' and depth == 0: return a - 1, t

def main():
    G, T0 = {}, time.monotonic()
    data = {p: full(p) for p in GROUPS}
    data['train'] = train_stream(2800)
    F, bad = {}, []
    for p, rows in data.items():
        F[p] = []
        for r in rows:
            e = prep(r['code']); (a, b), (c, d) = token_spans(r, e)
            i, el = target_markers(r, e)
            if e.unknown or len(e.ids) > MAX or ast_label(r['code'], r['act']) != r['label'] or e.symbols[i] != 'if': bad.append(r['id'])
            sy = e.symbols
            F[p].append({'else_before_update': 'else' in sy[:c], 'n_else': sy.count('else'), 'n_if': sy.count('if'), 'n_if_before': sy[:c].count('if'),
                'n_else_before': sy[:c].count('else'), 'update_index': c, 'cond_index': a, 'length': len(sy), 'u': r['u'], 'v': r['v'], 'structure': r['structure'],
                'depth': sy[:c].count('<INDENT>') - sy[:c].count('<DEDENT>'), 'gap_if': c - i, 'gap_cond_end': c - b, **{f'gap_mod{q}': (c - i) % q for q in (2, 3, 4, 5, 6, 7)}, 'op': r['op'], 'neg': r['neg'], 'op&neg': (r['op'], r['neg']), 'op&branch': (r['op'], r['branch']), 'neg&branch': (r['neg'], r['branch']),
                '_ids': e.ids, '_exact': tuple(sy), '_e': e})
    rng_ = {k: [min(f[k] for f in F['train']), max(f[k] for f in F['train'])] for k in ('update_index', 'cond_index', 'length')}
    out = {p: sum(not (lo <= f[k] <= hi) for f in F[p] for k, (lo, hi) in rng_.items()) for p in GROUPS}
    G['G1'] = dict(passed=not bad and not any(out.values()), bad=len(bad), train_range=rng_, outside=out, max_len={p: max(f['length'] for f in F[p]) for p in F})
    oc = {p: [(f, r['label']) for f, r in zip(F[p], data[p]) if r['type'] == 'octet'] for p in F}
    res = {}
    for k in [k for k in F['train'][0] if k[0] != '_']:
        m = defaultdict(int)
        for f, y in oc['train']: m[f[k]] += y
        res[k] = {p: round(100 * np.mean([(1 if m[f[k]] > 0 else -1) == y for f, y in oc[p]]), 1) for p in GROUPS}
    def X(p, mu=None, sd=None):
        A = np.array([np.r_[np.bincount(f['_ids'], minlength=len(c2.VOCAB)), f['length'], f['update_index'], f['cond_index'], f['gap_if']] for f, _ in oc[p]], float)
        if mu is None: mu, sd = A.mean(0), A.std(0); sd[sd == 0] = 1
        return np.c_[(A - mu) / sd, np.ones(len(A))], mu, sd
    A, mu, sd = X('train'); w = np.linalg.solve(A.T @ A + np.eye(A.shape[1]), A.T @ np.array([y for _, y in oc['train']]))
    ridge = {p: round(100 * np.mean(np.where(X(p, mu, sd)[0] @ w > 0, 1, -1) == [y for _, y in oc[p]]), 1) for p in GROUPS}
    big = {}
    for p in GROUPS:
        rg, rows = random.Random(990 + len(p)), []
        for g in range(160): rows += [r for r in group(rg, p, g, STRUCT[p][g % 4]) if r['type'] == 'octet']
        fs = []
        for r in rows:
            e = prep(r['code']); (a, b), (c, d) = token_spans(r, e)
            fs.append(dict(update_index=c, gap_if=c - a + 1, gap_cond_end=c - b, **{f'gap_mod{q}': (c - a + 1) % q for q in (2, 3, 4, 5, 6, 7)}))
        for k in fs[0]:
            m = defaultdict(int)
            for f, y in oc['train']: m[f[k]] += y
            big.setdefault(k, {})[p] = round(100 * np.mean([(1 if m[f[k]] > 0 else -1) == r['label'] for f, r in zip(fs, rows)]), 1)
    worst = max(abs(v - 50) for k, q in res.items() if k not in big for v in q.values())
    worst_big = max(v for q in big.values() for v in q.values())
    G['G2'] = dict(passed=worst <= 5 and worst_big <= 60 and max(ridge.values()) <= 60, worst_dev=worst, worst_position=worst_big, ridge=ridge, large_sample=big, single=res)
    m = build('N', 22401).eval(); rg = random.Random(3); far_, in_, n = 0.0, 0.0, 0
    with torch.no_grad():
        for r in data['near'][:2] + data['far'][:2] + data['novel'][:2]:
            batch, spans, ex = make_batch([r]); a, b = spans[0][1]
            ts = [t for t in range(len(ex[0].ids)) if t % 4 == 0 or a - 5 < t < b + 5]
            big = {k: v.repeat(len(ts), *[1] * (v.dim() - 1)) for k, v in batch.items() if torch.is_tensor(v)}
            for q, t in enumerate(ts):
                big['tokens'][q, t] = rg.choice([i for i in range(2, len(c2.VOCAB)) if i != int(batch['tokens'][0, t])])
                big['fibre'][q, t] = torch.tensor(c2.identity_fibre(f'[alias_{rg.randrange(10**5)}]'))
            df = (m({**batch, **big}, spans * len(ts))['py'] - m(batch, spans)['py']).abs().amax(-1).tolist()
            for t, v in zip(ts, df):
                if t < a - 3 or t > b + 2: far_ = max(far_, v); n += 1
                else: in_ = max(in_, v)
    G['G3'] = dict(passed=far_ < 1e-5 < in_, max_change_outside=far_, max_change_inside=in_, probes=n)
    import re
    def collapse(code):
        c = code.split('(')[1].split(')')[0].split(', ')[3]; keep = []
        fl = {f.format(c=c) for f in FILL}
        for l in code.splitlines():
            if l.strip() not in fl: keep.append(l)
        ren = {}
        return re.sub(r"[a-z]+", lambda q: q[0] if q[0] in c2.INDEX else ren.setdefault(q[0], f'n{len(ren)}'), '\n'.join(keep))
    ex_, co_ = {f['_exact'] for f in F['train']}, {collapse(r['code']) for r in data['train']}
    sh = {p: dict(exact=round(100 * np.mean([f['_exact'] in ex_ for f, _ in oc[p]]), 1), collapsed=round(100 * np.mean([collapse(r['code']) in co_ for r in data[p] if r['type'] == 'octet']), 1)) for p in GROUPS}
    G['G4'] = dict(passed=sh['far']['exact'] == 0 and sh['novel']['collapsed'] == 0, seen_in_training=sh)
    import importlib.util
    st = json.load(open(HERE.parent / 'branch01/order_c.json'))['c']
    G['C1'] = {}
    for seed in (22301, 22302):
        m = BranchReader('E'); m.load_state_dict(torch.load(HERE.parent / f'branch01/runs/E-{seed}/model.pt')); m.eval()
        for p in ('far', 'novel'):
            rows = [(r, f['_e']) for r, f in zip(data[p], F[p]) if r['type'] == 'octet'][::4]
            hit = []
            with torch.no_grad():
                for k in range(0, len(rows), 16):
                    R = rows[k:k + 16]; batch, spans, _ = make_batch([r for r, _ in R]); _, e = m.encode(batch)
                    for j, (r, x) in enumerate(R):
                        t = target_markers(r, x)[r['branch'] == 'else']; a, b = spans[j][1]
                        hit.append(bool((e[j, :, a:b, t] != 0).any() or (e[j, :, t, a:b] != 0).any()))
            G['C1'][f'{p}-{seed}'] = [round(100 * np.mean(hit), 1), len(hit)]
    G['C1']['stop'] = all(v[0] < 20 for v in G['C1'].values())
    batch, spans, _ = make_batch(train_stream(BATCH), random.Random(22401 * 7 + 1))
    with torch.no_grad(): e = build('E', 22401).train()(batch, spans)['edge']
    json.dump(dict(c=float(e[e != 0].mean()), nonzero=int((e != 0).sum())), open(HERE / 'order_c.json', 'w'))
    G['order_c'] = float(e[e != 0].mean()); G['seconds'] = time.monotonic() - T0; G['time'] = now()
    s = json.dumps(G, indent=1, default=lambda o: o.item()); open(HERE / 'gates.json', 'w').write(s); print(s)

if __name__ == '__main__':
    with compute_lock('branch reader 02 gates'): main()
