import json, time, datetime
from collections import defaultdict
from itertools import combinations
import numpy as np, torch
from gen_branch import *
from train_branch import *
from branch_reader import *

G = {}
def rd(f): return [json.loads(l) for l in open(HERE / f, encoding='utf-8')]
def full(p):
    gold = {g['id']: g for g in rd(f'eval/{p}-gold.jsonl')}
    return [{**r, **gold[r['id']]} for r in rd(f'eval/{p}-inputs.jsonl')]

# 1
longest, bad = {}, []
for p in GROUPS:
    for r in full(p):
        try:
            e = c2.prepare(r['id'], r['code']); token_spans(r, e)
            longest[p] = max(longest.get(p, 0), len(e.ids))
            if e.unknown or ast_label(r['code'], r['act']) != r['label']: bad.append(r['id'])
        except Exception as x: bad.append([r['id'], repr(x)])
G['gate1'] = dict(passed=not bad and max(longest.values()) <= 128, max_tokens=longest, bad=bad)

# 2
train_rows = train_stream(2000)
def balance(rows):
    cell = defaultdict(list)
    fac = ('op', 'neg', 'branch', 'd', 'b', 'kind')
    for r in rows:
        if r['type'] != 'octet': continue
        for f in fac: cell[f'{f}={r[f]}'].append(r['label'] == 1)
        for f, g in combinations(fac[:3], 2): cell[f'{f}={r[f]}&{g}={r[g]}'].append(r['label'] == 1)
    return {k: [round(100 * sum(v) / len(v), 2), len(v)] for k, v in sorted(cell.items())}
bal = {k: balance(v) for k, v in dict(train=train_rows, near=full('near'), far=full('far')).items()}
def feats(rows):
    X = []
    for r in rows:
        ids = c2.prepare(r['id'], r['code']).ids
        X.append(np.append(np.bincount(ids, minlength=len(c2.VOCAB)), len(ids)))
    return np.array(X, float)
oc = lambda rows: [r for r in rows if r['type'] == 'octet']
tr, ne = oc(train_rows), oc(full('near'))
A, B = feats(tr), feats(ne)
mu, sd = A.mean(0), A.std(0) + 1e-9
sd[A.std(0) == 0] = 1
A, B = np.c_[(A - mu) / sd, np.ones(len(A))], np.c_[(B - mu) / sd, np.ones(len(B))]
w = np.linalg.solve(A.T @ A + np.eye(A.shape[1]), A.T @ np.array([r['label'] for r in tr]))
ridge = 100 * float(np.mean(np.where(B @ w > 0, 1, -1) == np.array([r['label'] for r in ne])))
ok = all(abs(v[0] - 50) <= 3 for k in ('train', 'far') for v in bal[k].values())
G['gate2'] = dict(passed=ok and ridge <= 60, ridge_near=ridge, balance=bal)

# 3
m = build('N', 22301).eval()
worst_far, worst_in, n = 0.0, 0.0, 0
import random as R
rng = R.Random(3)
with torch.no_grad():
    for r in (full('near')[:4] + full('far')[:4]):
        batch, spans, ex = make_batch([r])
        base = m(batch, spans)['py']
        a, b = spans[0][1]
        L = len(ex[0].ids)
        for t in range(L):
            if t % 2 and not (a - 5 < t < b + 5): continue
            alt = {k: v.clone() for k, v in batch.items()}
            alt['tokens'][0, t] = rng.choice([i for i in range(2, len(c2.VOCAB)) if i != int(batch['tokens'][0, t])])
            alt['fibre'][0, t] = torch.tensor(c2.identity_fibre(f'[alias_{rng.randrange(10**5)}]'))
            df = float((m(alt, spans)['py'] - base).abs().max())
            if t < a - 3 or t > b - 1 + 3: worst_far = max(worst_far, df); n += 1
            else: worst_in = max(worst_in, df)
G['gate3'] = dict(passed=worst_far < 1e-5, max_change_outside=worst_far, max_change_inside=worst_in, probes=n)

# 4
m = build('E', 22301)
t = time.monotonic(); h, st = train(m, 22301, 40, train_stream(40 * BATCH)); s_step = (time.monotonic() - t) / 40
fr = load_inputs('far'); t = time.monotonic(); predict(m, fr[:96]); s_row = (time.monotonic() - t) / 96
first, last = (sum(x['total'] for x in q) / 10 for q in (h[:10], h[30:]))
proj = 6 * (400 * s_step + (240 + 480 + 120 * 3 + 24) * s_row) / 60
G['gate4'] = dict(passed=st == 'completed' and last < first and all(x['scale_grad'] > 0 for x in h), status=st,
                  loss_1_10=first, loss_31_40=last, scale_grad_min=min(x['scale_grad'] for x in h),
                  s_per_step=s_step, s_per_row_far=s_row, projected_minutes_all=proj, within_35=proj <= 35)
G['time'] = now()
json.dump(G, open(HERE / 'gates.json', 'w'), indent=1)
print(json.dumps({k: ({a: b for a, b in v.items() if a != 'balance'} if isinstance(v, dict) else v) for k, v in G.items()}, indent=1))
