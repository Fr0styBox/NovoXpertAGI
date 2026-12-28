"""Reconcile corrected Brain 01.3 aggregates. Usage: python -B audit_013.py RETURN.zip"""
import json
import sys
from math import isclose
from statistics import mean
from zipfile import ZipFile


def check(x, y, where):
    if not isclose(x, y, abs_tol=1e-7):
        raise ValueError(f"{where}: {x} != {y}")


def audit(path):
    with ZipFile(path) as z:
        item, = [i for i in z.infolist() if i.filename.split('/')[-1] == 'metrics.json']
        if item.file_size > 4000000:
            raise ValueError('Unexpected metrics size')
        d = json.loads(z.read(item))
    if d['schema'] != 'brain01.3-return/1':
        raise ValueError('Expected Brain 01.3 return')
    r = d['results']
    base, arms = r['Q0']['view'], r['arms']
    fields = tuple(base['all'])
    tables = {k: r['Q0'][k] for k in ('view', 'plain')}
    tables.update(arms)
    for key, table in tables.items():
        for g, n in [('4', 200), ('8', 200), ('all', 400)]:
            x = table[g]
            check(x['q1'] + x['wrong1'] + x['open1'], n, (key, g, 'current'))
            check((x['q2'] + x['q3']) / 2, x['future'], (key, g, 'future'))
            check(x['future'] + x['open_future'] + x['wrong_future'], n, (key, g, 'future totals'))
        for k in fields:
            check(table['4'][k] + table['8'][k], table['all'][k], (key, k))

    def contrast(key, rows, a, b):
        for g, row in rows.items():
            for f in fields:
                check(row[f], a[g][f] - b[g][f], (key, g, f))
                if f + '_by_replica' in row:
                    check(mean(row[f + '_by_replica']), row[f], (key, g, f, 'replicas'))

    contrast('inverse', r['Q0']['view_minus_plain'], base, r['Q0']['plain'])
    for key, rows in r['against_Q0'].items():
        contrast(key, rows, arms[key], r['Q0']['plain'] if '|plain' in key else base)
    for key, rows in r['pairs'].items():
        pair, rate, budget = key.rsplit(' ', 2)
        a, b = pair.removesuffix('|plain').split('-')
        suffix = '|' + rate + ('|plain' if '|plain' in pair else '') + ' ' + budget
        contrast(key, rows, arms[a + suffix], arms[b + suffix])
    for key, row in r['transfer'].items():
        check(row['hidden answers repaired'] - row['hidden answers damaged'],
              2 * (arms[key + ' Q25']['all']['future'] - base['all']['future']), key)

    out = {'scope': 'Corrected aggregates only. No reader, planner, hidden identity or story validation.',
           'checked': {'arm_rows': 3 * len(arms), 'baseline_rows': 6,
                       'contrasts_vs_Q0': 3 * len(r['against_Q0']),
                       'between_arm_contrasts': 3 * len(r['pairs']),
                       'hidden_transfer_totals': len(r['transfer'])},
           'unit': 'Means at 5% simulated error over ten repetitions of the same 400 stories. Q counts per 200.',
           'Q0_with_inverse': {k: base['all'][k] for k in ('q1', 'wrong1', 'open1', 'q2', 'q3', 'pairs')},
           'Q10_correct': {}, 'Q25': {}}
    for name in ('H', 'W', 'T', 'Mix', 'T2', 'D', 'S', 'P'):
        k = name + '|0.05'
        out['Q10_correct'][name] = arms[k + ' Q10']['all']['q1']
        x, tr = arms[k + ' Q25']['all'], r['transfer'][k]
        row = {field: x[field] for field in out['Q0_with_inverse']}
        row.update(hidden_gains=tr['hidden answers repaired'], hidden_losses=tr['hidden answers damaged'],
                   hidden_net_of_800=round(2 * (x['future'] - base['all']['future']), 2))
        out['Q25'][name] = row
    return out


if __name__ == '__main__':
    print(json.dumps(audit(sys.argv[1]), indent=2))
