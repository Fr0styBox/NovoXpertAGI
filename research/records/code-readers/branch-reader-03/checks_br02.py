"""Forward-only checks 1-4 of the proposal on the saved BR02 model E-22401. Reads branch02, writes only checks_br02.json here.
Usage: checks_br02.py 1 | checks_br02.py all"""
import json, random, re, sys, time
from collections import Counter
sys.path.insert(1, str(__import__('pathlib').Path(__file__).resolve().parents[1]) + '/branch-reader-02')
import numpy as np, torch
import gen_branch2 as g2
from train_branch2 import build, load_inputs, make_batch, CLASSES, HERE as B2
from branch_reader3 import pointing
from gen_branch3 import HERE, target_markers
from lock import compute_lock, JOB
from spent import Ledger

R = json.load(open(HERE / 'checks_br02.json')) if (HERE / 'checks_br02.json').exists() else {}
pct = lambda v: round(100 * float(np.mean(v)), 1) if len(v) else None


def rows_of(p):
    gold = {g['id']: g for g in map(json.loads, open(B2 / f'eval/{p}-gold.jsonl'))}
    return [{**r, **gold[r['id']]} for r in load_inputs(p)]


def put():
    (HERE / 'checks_br02.json').write_text(json.dumps(R, indent=1, default=float))


def check1():
    q = lambda v: [int(np.percentile(v, k)) for k in (5, 25, 50, 75, 95)]
    gap = {}
    for name, rows in (('train', g2.train_stream(800)), ('far', rows_of('far'))):
        G = {}
        for r in rows:
            (a, b), (u, _) = g2.token_spans(r, g2.prep(r['code']))
            for k in ({'octet': 'octet ' + r['branch']}.get(r['type'], r['type']), 'octet' if r['type'] == 'octet' else 'none'):
                G.setdefault(k, []).append(u - b)
        gap[name] = {k: q(v) for k, v in sorted(G.items())}
        gap[name + '_raw'] = G
    tr, fa = gap.pop('train_raw'), gap.pop('far_raw')
    # nearest training rows by gap: what share of them is `none`, seen from far octet rows
    o, n = np.array(tr['octet']), np.array(tr['none'])
    share = []
    for v in fa['octet']:
        a, b = np.mean(abs(o - v) <= 3), np.mean(abs(n - v) <= 3)
        share.append(b / (a + b) if a + b else np.nan)
    P = {r['id']: r for r in map(json.loads, open(B2 / 'runs/E-22401/pred-far.jsonl'))}
    main, y = Counter(), Counter()
    for r in rows_of('far'):
        main[f"{r['label']}->{P[r['id']]['main']}"] += 1
        y[f"{('then', 'else', 'none')[r['y']]}->{('then', 'else', 'none')[P[r['id']]['y']]}"] += 1
    R['1'] = dict(gap_percentiles_5_25_50_75_95=gap, class_balanced_none_share_at_far_octet_gaps=round(float(np.nanmean(share)), 3),
                  far_main=dict(sorted(main.items())), far_branch_head=dict(sorted(y.items())))


@torch.no_grad()
def forward(m, rows, tick, knock=False):
    out, rg = [], random.Random(7)
    for k in range(0, len(rows), 16):
        rs = rows[k:k + 16]
        batch, spans, ex = make_batch(rs)
        state, edge = m.encode(batch)

        def heads(e):
            h = m.context(state, e, batch)
            x, y = [torch.stack([h[b, s[i][0]:s[i][1]].mean(0) for b, s in enumerate(spans)]) for i in (0, 1)]
            return m.main(torch.cat([x, y, x * y], -1)).softmax(-1), m.aux_y(y).argmax(-1)
        base, yh = heads(edge)
        cut = {}
        info = []
        for j, r in enumerate(rs):
            e, (a, b) = ex[j], spans[j][1]
            t = target_markers(r, e)[r['y']] if r['y'] < 2 else None
            marks = [i for i, s in enumerate(e.symbols) if s in ('if', 'else')]
            far = lambda i: not a - 3 <= i < b + 3
            fill = [i for i, s in enumerate(e.symbols) if s in ('+=', '-', '+', '=') and far(i)]
            info.append((t, marks, [i for i in marks if far(i)], rg.sample(fill, min(len(fill), len(marks))), a, b))
        if knock:
            for name, pick in (('governing marker', lambda q: [q[0]]), ('one filler token', lambda q: q[3][:1]),
                               ('all markers', lambda q: q[1]), ('as many filler tokens', lambda q: q[3])):
                e = edge.clone()
                for j, q in enumerate(info):
                    if q[0] is not None:
                        ts = pick(q)
                        e[j][:, q[4]:q[5], ts] = 0
                        e[j][:, ts, q[4]:q[5]] = 0
                cut[name] = heads(e)[0]
        for j, r in enumerate(rs):
            t, marks = info[j][:2]
            rec = dict(r, main=CLASSES[int(base[j].argmax())], y_hat=int(yh[j]))
            if t is not None:
                s = pointing(edge[j], len(ex[j].ids), spans[j][1])
                v = s.mean(0)
                rec.update(rank=1 + int((v[marks] > v[t]).sum()), markers=len(marks), top=float((s.argmax(-1) == t).float().mean()))
                c = CLASSES.index(r['label'])
                rec['p'] = float(base[j, c])
                rec['cut'] = {n: (float(q[j, c]), int(q[j].argmax()) == c) for n, q in cut.items()}
            out.append(rec)
        tick()
    return out


def acc(rows, key=None):
    o = [r for r in rows if r['type'] == 'octet']
    f = lambda v: pct([r['main'] == r['label'] for r in v])
    return f(o) if key is None else {str(k): [f([r for r in o if r[key] == k]), sum(r[key] == k for r in o)] for k in sorted({r[key] for r in o}, key=str)}


def ranks(rows):
    o = [r for r in rows if r['type'] == 'octet']
    s = lambda v: dict(rows=len(v), mean_rank=round(np.mean([r['rank'] for r in v]), 2), chance=round(np.mean([(r['markers'] + 1) / 2 for r in v]), 2),
                       rank_one=pct([r['rank'] == 1 for r in v]), strongest_of_all_tokens=pct([r['top'] for r in v]))
    return dict(all=s(o), **{b: s([r for r in o if r['branch'] == b]) for b in ('then', 'else')},
                correct=s([r for r in o if r['main'] == r['label']]) if any(r['main'] == r['label'] for r in o) else None)


def shorten(r):
    """far octet row with fillers deleted between the target `if` and the update until d = 3. In BR02 the d of an
    `else` row counts the fillers of the closed `then` body too: one stays there and two after the `else`."""
    L = r['code'].split('\n')
    c = r['code'].split('(')[1].split(')')[0].split(', ')[3]
    fl = {f.format(c=c) for f in g2.FILL}
    act = next(i for i, l in enumerate(L) if l.strip() == r['act'])
    i0 = next(i for i, l in enumerate(L) if l.strip() == f"if {r['cond']}:")
    f = [i for i in range(i0 + 1, act) if L[i].strip() in fl]
    assert len(f) == r['d'], (len(f), r['d'])
    keep = set(f[-3:])
    if r['branch'] == 'else':
        pad = L[i0][:len(L[i0]) - len(L[i0].lstrip())]
        e = next(i for i in range(i0 + 1, len(L)) if L[i] == pad + 'else:')
        keep = {[i for i in f if i < e][-1], *[i for i in f if i > e][-2:]}
    assert len(keep) == 3
    return dict(r, code='\n'.join(l for i, l in enumerate(L) if i not in f or i in keep))


def rest(tick):
    keep = {f'far{i}' for i in range(16)}
    farr = [r for r in rows_of('far') if r['type'] == 'octet' and r['group'] in keep]
    short = [shorten(r) for r in farr]
    assert all(g2.ast_label(r['code'], r['act']) == r['label'] for r in short)
    m = build('E', 22401)
    m.load_state_dict(torch.load(B2 / 'runs/E-22401/model.pt'))
    m.eval()
    if '2' not in R:
        rg, fresh = random.Random(99071), []
        for k in range(24):
            fresh += [r for r in g2.group(rg, 'train', k, g2.TRAIN_S[k % 4]) if r['type'] == 'octet']
        for i, r in enumerate(fresh):
            r['id'] = f'fresh-{i}'
        fr = forward(m, fresh, tick)
        H = json.load(open(B2 / 'runs/E-22401/train_log.json'))['history']
        t = [h['total'] for h in H]
        R['2'] = dict(rows=len(fr), accuracy=acc(fr), by_d=acc(fr, 'd'), by_branch=acc(fr, 'branch'), by_structure=acc(fr, 'structure'),
                      branch_head=pct([r['y_hat'] == r['y'] for r in fr]), abstained=sum(r['main'] == 0 for r in fr),
                      loss_slope_last_100_steps_per_100=round(float(np.polyfit(range(100), t[-100:], 1)[0] * 100), 3),
                      loss_means_of_50=[round(float(np.mean(t[i:i + 50])), 3) for i in range(0, 350, 50)])
    put()
    near = forward(m, [r for r in rows_of('near') if r['type'] == 'octet'], tick, knock=True)
    far = forward(m, farr, tick)
    ok = [r for r in near if r['main'] == r['label']]
    R['3'] = dict(near=ranks(near), far=ranks(far), knockout_on_correct_near_rows={
        n: dict(rows=len(ok), still_correct=pct([r['cut'][n][1] for r in ok]), mean_probability_drop=round(float(np.mean([r['p'] - r['cut'][n][0] for r in ok])), 3))
        for n in ok[0]['cut']})
    put()
    sh = forward(m, short, tick)
    R['4'] = dict(rows=len(far), far=acc(far), shortened_to_d3=acc(sh), far_by_branch=acc(far, 'branch'), shortened_by_branch=acc(sh, 'branch'),
                  shortened_by_structure=acc(sh, 'structure'), near_d3=acc([r for r in near if r['d'] == 3]), abstained=[sum(r['main'] == 0 for r in q) for q in (far, sh)])


if __name__ == '__main__':
    with compute_lock(JOB + ' checks', wait=3000), Ledger(HERE / 'spent.json').timed('checks_br02.py ' + ' '.join(sys.argv[1:])) as tick:
        check1()
        put()
        tick()
        if 'all' in sys.argv:
            rest(tick)
    put()
    print(json.dumps(R, default=float))
