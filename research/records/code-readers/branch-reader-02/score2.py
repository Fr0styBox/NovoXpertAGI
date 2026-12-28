"""Metrics and mechanical rules, from prediction and gold files only."""
import json, random, sys
from pathlib import Path
H = Path(__file__).resolve().parent
rd = lambda f: [json.loads(l) for l in open(H / f, encoding='utf-8')]
pct = lambda v: round(100 * sum(v) / len(v), 1) if v else None
SEEDS, PANELS = (22401, 22402), ('near', 'far', 'novel')
gold = {p: {g['id']: g for g in rd(f'eval/{p}-gold.jsonl')} for p in PANELS}

def groups(run, p):
    P = {r['id']: r for r in rd(f'runs/{run}/pred-{p}.jsonl')}
    assert set(P) == set(gold[p])
    out = {}
    for i, g in gold[p].items(): out.setdefault(g['group'], []).append((g, P[i]))
    return out

def panel(run, p):
    Gs = groups(run, p); rows = [x for v in Gs.values() for x in v]
    O = [x for x in rows if x[0]['type'] == 'octet']; Z = [x for x in rows if x[0]['type'] != 'octet']
    hit = lambda x: x[1]['main'] == x[0]['label']
    quart = [all(hit(x) for x in v if x[0]['type'] == 'octet' and x[0]['neg'] == n) for v in Gs.values() for n in (0, 1)]
    by = lambda k: {str(a): pct([hit(x) for x in O if x[0][k] == a]) for a in sorted({x[0][k] for x in O}, key=str)}
    ms = sorted(x[1]['mass'] for x in rows)
    return dict(octet_rows=[sum(map(hit, O)), len(O)], accuracy=pct([hit(x) for x in O]),
                octets=[sum(all(hit(x) for x in v if x[0]['type'] == 'octet') for v in Gs.values()), len(Gs)], quartets=[sum(quart), len(quart)],
                sign_errors=sum(x[1]['main'] == -x[0]['label'] for x in O), abstained=sum(x[1]['main'] == 0 for x in O),
                wrong_acceptances=[sum(not hit(x) for x in Z), len(Z)], wrong_after=sum(not hit(x) for x in Z if x[0]['type'] == 'after'),
                wrong_other=sum(not hit(x) for x in Z if x[0]['type'] == 'other'),
                condition_head=pct([x[1]['x'] == x[0]['x'] for x in O]), branch_head=pct([x[1]['y'] == x[0]['y'] for x in O]),
                by_structure=by('structure'), by_branch=by('branch'), by_neg=by('neg'), mass=[ms[0], ms[len(ms) // 2], ms[-1]])

def boot(e, d, p, n=2000):
    A, B = groups(e, p), groups(d, p); rg = random.Random(1)
    f = lambda v: sum(x[1]['main'] == x[0]['label'] for x in v if x[0]['type'] == 'octet') / 8
    D = [f(A[g]) - f(B[g]) for g in A]
    s = sorted(100 * sum(rg.choices(D, k=len(D))) / len(D) for _ in range(n))
    return [round(s[int(.025 * n)], 1), round(s[int(.975 * n)], 1)]

R = {}
for a in 'ED':
    for s in SEEDS:
        run = f'{a}-{s}'; lf = H / 'runs' / run / 'train_log.json'
        L = json.load(open(lf)) if lf.exists() else dict(status='not run')
        if L['status'] != 'completed': R[run] = dict(status=L['status']); continue
        tm = json.load(open(H / 'runs' / run / 'mass-train.json'))
        R[run] = dict(status='completed', steps=L['steps_done'], train_seconds=round(L['train_seconds']), eval_seconds=round(L['eval_seconds']),
                      last50={k: round(sum(h[k] for h in L['history'][-50:]) / 50, 3) for k in ('main', 'x', 'y', 'geometry', 'acc')},
                      train_mass=[min(tm), max(tm)], panels={p: panel(run, p) for p in PANELS})
acc = lambda a, s, p: R[f'{a}-{s}']['panels'][p]['accuracy'] if R[f'{a}-{s}']['status'] == 'completed' else None
V = {}
have = [s for s in SEEDS if acc('E', s, 'near') is not None]
V['valid'] = {s: acc('E', s, 'near') >= 90 for s in have}
for p in ('far', 'novel'):
    both = [s for s in have if acc('D', s, p) is not None]
    diff = {s: round(acc('E', s, p) - acc('D', s, p), 1) for s in both}
    v = dict(E={s: acc('E', s, p) for s in have}, D={s: acc('D', s, p) for s in both}, E_minus_D=diff,
             interval={s: boot(f'E-{s}', f'D-{s}', p) for s in both}, seeds=len(both))
    v['scope_read'] = bool(have) and all(acc('E', s, p) >= 75 for s in have)
    q = list(diff.values())
    v['geometry'] = ('not tested' if not q else 'induced geometry contributes' if min(q) >= 10 else 'order-only better' if max(q) <= -10
                     else 'unresolved, difference inside 10 points' if all(abs(x) < 10 for x in q) else 'inconclusive, seeds disagree')
    V[p] = v
V['negative_for_scope'] = len(have) == 2 and all(V['valid'].values()) and all(acc('E', s, p) < 60 for s in have for p in ('far', 'novel'))
V['final'] = ('undertrained, no conclusion' if not have or not all(V['valid'].values()) else
              ' | '.join(f"{p}: scope {'read' if V[p]['scope_read'] else 'not read'}; {V[p]['geometry']}" for p in ('far', 'novel'))
              + (' | negative for scope' if V['negative_for_scope'] else ''))
json.dump(dict(verdict=V, runs=R), open(H / 'results.json', 'w'), indent=1); print(json.dumps(V, indent=1))
