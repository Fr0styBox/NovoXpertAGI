"""score3.py on hand-made predictions with known answers."""
import json
from pathlib import Path
from score3 import panel, decide, load_gold
H = Path(__file__).resolve().parent
G = load_gold(H / 'eval')
pt = {'if': [1.0, 1.0], 'else': [2.0, 0.0], 'markers': 5}


def P(p, f):
    return [dict(id=i, main=f(g)[0], x=f(g)[1], y=f(g)[2], mass=1.0, pointing=pt) for i, g in G[p].items()]


for p, n in (('near', 16), ('inter', 24), ('extra', 24)):
    a = panel(G[p], P(p, lambda g: (g['label'], g['x'], g['y'])))                           # all correct
    assert a['accuracy'] == a['condition_head'] == a['branch_head'] == a['all_rows'] == 100 and a['octets'] == [n, n] and a['quartets'] == [2 * n, 2 * n]
    assert a['octet_rows'] == [8 * n, 8 * n] and a['confusion']['0'] == {'-1': 0, '0': 2 * n, '1': 0} and a['wrong_acceptances'] == {'after': [0, n], 'other': [0, n]}
    assert a['pointing']['mean_rank'] == 1.5 and a['pointing']['rank_one'] == 50.0 and a['pointing']['chance_rank'] == 3.0
    a = panel(G[p], P(p, lambda g: (0, 0, 2)))                                              # all abstain
    assert a['accuracy'] == 0 and a['abstained'] == 8 * n and a['sign_errors'] == 0 and a['octets'][0] == a['quartets'][0] == 0
    assert a['all_rows'] == 20.0 and a['condition_head'] == 50.0 and a['wrong_acceptances'] == {'after': [0, n], 'other': [0, n]}
    a = panel(G[p], P(p, lambda g: (1, 1, 0)))                                              # always +1
    assert a['accuracy'] == 50 and a['sign_errors'] == 4 * n and a['octets'][0] == a['quartets'][0] == 0 and a['wrong_acceptances'] == {'after': [n, n], 'other': [n, n]}
    a = panel(G[p], P(p, lambda g: (g['label'] if not g['neg'] else -g['label'], 0, 0)))    # negation ignored: one quartet per octet is right
    assert a['accuracy'] == 50 and a['quartets'] == [n, 2 * n] and a['octets'][0] == 0 and a['by_neg'] == {'0': 100.0, '1': 0.0}
    a = panel(G[p], P(p, lambda g: (g['label'] if g['branch'] == 'then' else 0, 0, 0)))     # reads `then` only
    assert a['accuracy'] == 50 and a['by_branch'] == {'else': 0.0, 'then': 100.0} and a['quartets'][0] == 0 and a['abstained'] == 4 * n
    first = sorted(i for i, g in G[p].items() if g['type'] == 'octet')[0]                   # one single error
    a = panel(G[p], P(p, lambda g: (g['label'] if g['id'] != first else 0, g['x'], g['y'])))
    assert a['octet_rows'] == [8 * n - 1, 8 * n] and a['octets'] == [n - 1, n] and a['quartets'] == [2 * n - 1, 2 * n]
a = panel(G['extra'], P('extra', lambda g: (g['label'], 0, 0)), 16)
assert a['octets'] == [16, 16]
for broken in (P('near', lambda g: (0, 0, 0))[1:], P('near', lambda g: (0, 0, 0)) + P('near', lambda g: (0, 0, 0))[:1]):
    try:
        panel(G['near'], broken)
        raise SystemExit('missing or duplicate prediction accepted')
    except AssertionError:
        pass

A = lambda n, i, x, d=95: dict(near=n, inter=i, extra=x, near_d3=d)
e, d, e2, s = 'E-23401', 'D-23401', 'E-23402', 'E-sup-23401'
g3 = {e: True, d: True}
cases = [
    ({}, 'no completed', None), ({e: A(0, 0, 0)}, 'not trainable', 1), ({e: A(89.9, 100, 100)}, 'not trainable', 1),
    ({e: A(90, 50, 50), d: A(90, 50, 50), s: A(95, 75, 80)}, 'the tensor can carry it', 0),
    ({e: A(90, 50, 50), d: A(90, 50, 50), s: A(95, 59, 40)}, 'mechanism limit', 1),
    ({e: A(90, 50, 50), d: A(90, 50, 50), s: A(95, 80, 40)}, 'split between panels', 0),
    ({e: A(90, 50, 50), d: A(90, 50, 50), s: A(80, 80, 90)}, 'capacity test not valid', 0),
    ({e: A(90, 50, 50, 84), d: A(90, 50, 50)}, 'inconclusive', 0),
    ({e: A(95, 75, 59.9), d: A(95, 70, 50), e2: A(95, 80, 55)}, 'extrapolation limit', 1),
    ({e: A(95, 85, 85), d: A(95, 75, 74), e2: A(95, 85, 80)}, 'edge readout ahead', 0),
    ({e: A(95, 85, 85), d: A(95, 75.1, 94.9), e2: A(95, 85, 80)}, 'unresolved', 1),
    ({e: A(95, 80, 80), d: A(95, 90, 91), e2: A(95, 85, 80)}, 'order-only better', 0),
    ({e: A(95, 74.9, 60), d: A(95, 20, 20), s: A(95, 80, 80)}, 'between 60 and 75', 0),
    ({e: A(100, 100, 100), d: A(100, 100, 100), e2: A(100, 100, 100)}, 'unresolved', 1),
]
for q, text, stops in cases:
    v = decide(q, True, g3)
    assert text in v['final'], (q, v['final'])
    assert stops is None or len(v['stop_section_4']) == stops, (q, v)
assert decide(cases[9][0], True, g3)['induced_wording_allowed'] and not decide(cases[9][0], True, {e: True, d: False})['induced_wording_allowed']
assert not decide(cases[9][0], True, {})['induced_wording_allowed'] and 'gates not passed' in decide(cases[9][0], False, g3)['final']
print('score3 tests passed:', len(cases), 'decision cases, 3 panels')
