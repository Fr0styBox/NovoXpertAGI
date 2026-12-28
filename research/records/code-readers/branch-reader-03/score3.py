"""Metrics and the proposal's decision rules, applied mechanically from prediction, gold and log files only."""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent
RUNS = ('E-23401', 'D-23401', 'E-23402', 'E-sup-23401')
PANELS, TEST = ('near', 'inter', 'extra'), ('inter', 'extra')
pct = lambda v: round(100 * sum(v) / len(v), 1) if v else None


def rd(f):
    return [json.loads(l) for l in open(f, encoding='utf-8')]


def load_gold(folder):
    return {p: {g['id']: g for g in rd(folder / f'{p}-gold.jsonl')} for p in PANELS}


def gid(g):
    return int(''.join(c for c in g['group'] if c.isdigit()))


def panel(gold, preds, groups=None):
    """gold {id: row}, preds [row]; groups: score only the first n groups"""
    want = {i: g for i, g in gold.items() if groups is None or gid(g) < groups}
    P = {r['id']: r for r in preds}
    assert len(P) == len(preds), 'duplicate prediction'
    assert set(want) <= set(P), 'missing predictions'
    Gs = {}
    for i, g in want.items():
        Gs.setdefault(g['group'], []).append((g, P[i]))
    rows = [x for v in Gs.values() for x in v]
    O, Z = ([x for x in rows if (x[0]['type'] == 'octet') == o] for o in (True, False))
    hit = lambda x: x[1]['main'] == x[0]['label']
    octs = [[x for x in v if x[0]['type'] == 'octet'] for v in Gs.values()]
    assert all(len(v) == 8 for v in octs)
    quart = [all(map(hit, [x for x in v if x[0]['neg'] == n])) for v in octs for n in (0, 1)]
    by = lambda k: {str(a): pct([hit(x) for x in O if x[0][k] == a]) for a in sorted({x[0][k] for x in O}, key=str)}
    out = dict(octet_rows=[sum(map(hit, O)), len(O)], accuracy=pct(list(map(hit, O))),
               octets=[sum(all(map(hit, v)) for v in octs), len(octs)], quartets=[sum(quart), len(quart)],
               all_rows=pct(list(map(hit, rows))),
               confusion={str(a): {str(b): sum(x[0]['label'] == a and x[1]['main'] == b for x in rows) for b in (-1, 0, 1)} for a in (-1, 0, 1)},
               branch_confusion={a: {b: sum(x[0]['y'] == i and x[1]['y'] == j for x in rows) for j, b in enumerate(('then', 'else', 'none'))}
                                 for i, a in enumerate(('then', 'else', 'none'))},
               abstained=sum(x[1]['main'] == 0 for x in O), sign_errors=sum(x[1]['main'] == -x[0]['label'] for x in O),
               wrong_acceptances={t: [sum(not hit(x) for x in Z if x[0]['type'] == t), sum(x[0]['type'] == t for x in Z)] for t in ('after', 'other')},
               condition_head=pct([x[1]['x'] == x[0]['x'] for x in O]), branch_head=pct([x[1]['y'] == x[0]['y'] for x in O]),
               by_d=by('d'), by_structure=by('structure'), by_branch=by('branch'), by_target=by('target'), by_neg=by('neg'))
    if 'pointing' in rows[0][1]:
        q = [(x[1]['pointing']['if' if x[0]['branch'] == 'then' else 'else'], x[1]['pointing']['markers']) for x in O]
        out['pointing'] = dict(mean_rank=round(sum(a[0] for a, _ in q) / len(q), 2), chance_rank=round(sum((n + 1) / 2 for _, n in q) / len(q), 2),
                               rank_one=pct([a[0] == 1 for a, _ in q]), strongest_edge_of_all_tokens=round(100 * sum(a[1] for a, _ in q) / len(q), 1))
        ms = sorted(x[1]['mass'] for x in rows)
        out['mass'] = [ms[0], ms[len(ms) // 2], ms[-1]]
    return out


def decide(A, gates_ok=True, g3=None):
    """A: {run: {panel: accuracy, 'near_d3': accuracy}} for completed runs. g3: {run: trained-model G3 passed}."""
    E, D, E2, SUP = (A.get(r) for r in RUNS)
    g3 = g3 or {}
    v = dict(rules=[], stop_section_4=[], provisional='one seed per arm, every outcome is provisional')
    if E is None:
        return dict(v, final='no completed E fit, no conclusion')
    v['valid'] = E['near'] >= 90
    if not v['valid']:
        v['rules'].append('E near below 90 after 700 steps: not trainable at this budget')
        v['stop_section_4'].append('E invalid again')
        if SUP is not None:
            v['diagnostic_E_sup'] = dict(SUP, reading='pointing supervision makes the task learnable at this budget: the training signal is the gap'
                                         if SUP['near'] >= 90 else 'not learned even with pointing supervision at this budget')
        return dict(v, final='not trainable at this budget')
    if not gates_ok:
        return dict(v, final='gates not passed, no conclusion')
    i, x = E['inter'], E['extra']
    if i < 60 and x < 60:
        if E['near_d3'] >= 85:
            v['rules'].append('scope is not carried across distance by the unsupervised readout')
        else:
            v['rules'].append('inter and extra below 60, but near d=3 below 85: distance cannot be separated from learning, inconclusive')
        if SUP is None:
            v['rules'].append('E-sup not available: mechanism limit not tested')
        elif SUP['near'] < 90:
            v['rules'].append('E-sup near below 90: capacity test not valid')
        elif min(SUP[p] for p in TEST) >= 75:
            v['rules'].append('E-sup at least 75 on both: the tensor can carry it, the training signal is the gap')
        elif max(SUP[p] for p in TEST) < 60:
            v['rules'].append('E-sup below 60 on both: mechanism limit of one-hop edges')
            v['stop_section_4'].append('E valid but below 60 with E-sup below 60')
        else:
            v['rules'].append('E-sup between the two lines or split between panels: inconclusive')
    elif i >= 75 and x < 60:
        v['rules'].append('extrapolation limit, not a scope limit')
    v['panels'] = {}
    for p in TEST:
        q = dict(E=E[p], line='at least 75' if E[p] >= 75 else 'below 60' if E[p] < 60 else 'between 60 and 75, inconclusive')
        if E2 is not None:
            q['E_second_seed'] = E2[p]
            q['second_seed_agrees'] = E2['near'] >= 90 and (E2[p] >= 75) == (E[p] >= 75) and (E2[p] < 60) == (E[p] < 60)
        if D is not None:
            q.update(D=D[p], E_minus_D=round(E[p] - D[p], 1))
            if E[p] >= 75:
                q['comparison'] = 'edge readout ahead' if E[p] - D[p] >= 10 else 'order-only better' if D[p] - E[p] >= 10 else 'unresolved'
            else:
                q['comparison'] = 'not applied, E below 75'
        else:
            q['comparison'] = 'D not available'
        v['panels'][p] = q
    comp = [q['comparison'] for q in v['panels'].values()]
    if 'unresolved' in comp and all(c in ('unresolved', 'not applied, E below 75') for c in comp):
        v['stop_section_4'].append('E - D unresolved with both gates passed')
    v['induced_wording_allowed'] = 'edge readout ahead' in comp and all(g3.get(r) is True for r in RUNS[:2])
    v['final'] = ' | '.join(v['rules'] + [f"{p}: E {q['E']} {q['line']}; {q['comparison']}" for p, q in v['panels'].items()])
    return v


def d3(pn):
    return pn['by_d'].get('3')


def score_folder(runs, gold, groups=None):
    R = {}
    for run in RUNS:
        f = runs / run / 'train_log.json'
        L = json.load(open(f)) if f.exists() else dict(status='not run')
        if L['status'] != 'completed':
            R[run] = dict(status=L['status'])
            continue
        tm = json.load(open(runs / run / 'mass-train.json'))
        R[run] = dict(status='completed', steps=L['steps_done'], train_seconds=round(L['train_seconds']), eval_seconds=round(L['eval_seconds']),
                      last50={k: round(sum(h[k] for h in L['history'][-50:]) / len(L['history'][-50:]), 3) for k in L['history'][-1] if k not in ('step', 'elapsed')},
                      trained_G3=L['trained_G3'], train_mass=[min(tm), max(tm)],
                      panels={p: panel(gold[p], rd(runs / run / f'pred-{p}.jsonl'), None if p == 'near' else groups) for p in PANELS})
        R[run]['mass_leaves_training_range'] = {p: not (min(tm) <= q['mass'][0] and q['mass'][-1] <= max(tm)) for p, q in R[run]['panels'].items()}
    return R


def accuracies(R):
    return {r: {**{p: q['panels'][p]['accuracy'] for p in PANELS}, 'near_d3': d3(q['panels']['near'])} for r, q in R.items() if q['status'] == 'completed'}


def main():
    st = json.load(open(H / 'state.json')) if (H / 'state.json').exists() else {}
    g = json.load(open(H / 'gates.json'))
    R = score_folder(H / 'runs', load_gold(H / 'eval'), st.get('groups'))
    V = decide(accuracies(R), g['all_passed'], {r: q['trained_G3']['passed'] for r, q in R.items() if q.get('trained_G3')})
    json.dump(dict(verdict=V, test_groups=st.get('groups') or 24, runs=R), open(H / 'results.json', 'w'), indent=1)
    print(json.dumps(V, indent=1))


if __name__ == '__main__':
    main()
