"""Post hoc check of Branch Reader 01: does the token gap `if` -> update predict the label? File reads only."""
import json, sys
from collections import defaultdict
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]) + '')
from gen_branch import HERE, train_stream, token_spans, c2
def gap(r):
    e = c2.prepare(r['id'], r['code']); (a, _), (u, _) = token_spans(r, e); return u - a
rd = lambda f: [json.loads(l) for l in open(HERE / f, encoding='utf-8')]
m, m6 = defaultdict(int), defaultdict(int)
for r in train_stream(1000):
    if r['type'] == 'octet': g = gap(r); m[g] += r['label']; m6[g % 6] += r['label']
out = dict(train_mod6={k: v for k, v in sorted(m6.items())})
for p in ('near', 'far', 'decoy'):
    G = {g['id']: g for g in rd(f'eval/{p}-gold.jsonl')}
    R = [(gap(r), G[r['id']]) for r in rd(f'eval/{p}-inputs.jsonl') if G[r['id']]['type'] == 'octet']
    s = lambda v: 1 if v > 0 else -1
    out[p] = dict(rows=len(R), mod6=100 * sum(s(m6[g % 6]) == y['label'] for g, y in R) / len(R), lookup_seen_gaps=100 * sum(g in m for g, _ in R) / len(R))
json.dump(out, open(HERE.parent / 'gap01/gap01.json', 'w'), indent=1); print(json.dumps(out))
