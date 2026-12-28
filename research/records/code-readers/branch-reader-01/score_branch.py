"""Section 6 metrics and mechanical section 7 rules, from prediction and gold files only (no torch)."""
import json
from pathlib import Path
H = Path(__file__).resolve().parent
rd = lambda f: [json.loads(l) for l in open(f, encoding='utf-8')]
pct = lambda v: round(100 * sum(v) / len(v), 2) if v else None

def seen_gold():
    return [dict(id=g['id'], type='octet', label=1 if g['polarity'] == 'present' else -1, group=f"{g['variant']}{g['kind']}",
                 branch=g['branch'], x=None, y=('then', 'else').index(g['branch']), marker_gap=None)
            for g in rd(str(__import__('pathlib').Path(__file__).resolve().parents[0]) + '/contrast-gold.jsonl')]

def panel(run, p):
    f = H / 'runs' / run / f'pred-{p}.jsonl'
    if not f.exists(): return None
    P = {r['id']: r for r in rd(f)}
    G = seen_gold() if p == 'seen24' else rd(H / f'eval/{p}-gold.jsonl')
    assert set(P) == {g['id'] for g in G}
    O = [g for g in G if g['type'] == 'octet']; Z = [g for g in G if g['type'] != 'octet']
    hit = lambda g: P[g['id']]['main'] == g['label']
    grp = {}
    for g in O: grp.setdefault(g['group'], []).append(hit(g))
    m = dict(octet_rows=len(O), octet_correct=sum(map(hit, O)), octet_accuracy=pct([hit(g) for g in O]),
             complete_octets=[sum(map(all, grp.values())), len(grp)],
             false_abstentions=sum(P[g['id']]['main'] == 0 for g in O),
             then_accuracy=pct([hit(g) for g in O if g['branch'] == 'then']),
             else_accuracy=pct([hit(g) for g in O if g['branch'] == 'else']),
             aux_y_branch_accuracy=pct([P[g['id']]['y'] == g['y'] for g in O]),
             aux_y_all_rows=pct([P[g['id']]['y'] == g['y'] for g in G]))
    if Z:
        m.update(aux_x_accuracy=pct([P[g['id']]['x'] == g['x'] for g in O]),
                 none_recall=pct([hit(g) for g in Z]), none_rows=len(Z), wrong_acceptances=sum(not hit(g) for g in Z),
                 none_recall_after=pct([hit(g) for g in Z if g['type'] == 'after']),
                 none_recall_other=pct([hit(g) for g in Z if g['type'] == 'other']))
    if p in ('near', 'kind', 'fill'):
        L = [g for g in O if g['marker_gap'] <= 3]; N = [g for g in O if g['marker_gap'] > 3]
        m.update(local=[pct([hit(g) for g in L]), len(L)], nonlocal_=[pct([hit(g) for g in N]), len(N)])
    if p != 'seen24' and run[0] == 'E':
        E = [g for g in O if g['branch'] == 'else']
        m['reach_else_share'] = pct([P[g['id']]['edge_else'] for g in E])
        m['reach_else_mean_worlds'] = round(sum(P[g['id']]['edge_else_worlds'] for g in E) / len(E), 2)
    return m

SEEDS = (22301, 22302)
R = {}
for a in 'END':
    for s in SEEDS:
        run = f'{a}-{s}'
        lf = H / 'runs' / run / 'train_log.json'
        if not lf.exists(): R[run] = dict(status='not run'); continue
        L = json.load(open(lf))
        R[run] = dict(status=L['status'], steps=L['steps_done'], train_seconds=L['train_seconds'], eval_seconds=L['eval_seconds'],
                      last50={k: sum(h[k] for h in L['history'][-50:]) / 50 for k in ('main', 'x', 'y', 'acc')},
                      panels={p: panel(run, p) for p in ('near', 'far', 'decoy', 'kind', 'fill', 'seen24')})

def rule(s):
    g = lambda a, p, k='octet_accuracy': (((R[f'{a}-{s}'].get('panels') or {}).get(p) or {}).get(k))
    e, n, d, near = g('E', 'far'), g('N', 'far'), g('D', 'far'), g('E', 'near')
    if None in (e, n, near): return 'incomplete', None
    en, nn = g('E', 'near', 'nonlocal_')[0], g('N', 'near', 'nonlocal_')[0]
    v = dict(E_near=near, E_far=e, N_far=n, D_far=d, E_nonlocal=en, N_nonlocal=nn)
    if near < 90: return 'inconclusive: reader undertrained', v
    if e >= 75 and e - n >= 10:
        if d is None: return 'edges contribute across distance (D not run)', v
        return ('edges contribute across distance; induced geometry specifically' if e - d >= 10 else
                'edges contribute across distance; nonlocal context is needed; induced geometry adds nothing over token order here'), v
    if en - nn >= 10 and e < 60: return 'edges contribute only at familiar distance', v
    if e - n < 10 and en - nn < 10: return 'negative', v
    return 'inconclusive: between thresholds', v

per = {s: rule(s) for s in SEEDS}
# D may exist for one seed only (drop 2): seeds must agree on the E/N rule; the D clause is then single-seed.
base = {s: r.split(' (D not run)')[0].split(';')[0] for s, (r, _) in per.items()}
names = set(base.values())
if len(names) == 1:
    final = names.pop()
    if final == 'edges contribute across distance':
        cl = [r.split('; ', 1)[1] for r, _ in per.values() if '; ' in r]
        final += '; ' + (' / '.join(sorted(set(cl))) + f' ({len(cl)} seed(s) of D)' if cl else 'D not run')
else:
    final = 'inconclusive: reader undertrained' if 'inconclusive: reader undertrained' in names else 'inconclusive: seeds disagree'
json.dump(dict(final_rule=final, per_seed={s: dict(rule=r, values=v) for s, (r, v) in per.items()}, runs=R),
          open(H / 'results.json', 'w'), indent=1)
print(final); print(json.dumps(per, indent=1))
