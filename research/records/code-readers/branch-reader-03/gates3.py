"""Gates of Branch Reader 03, data only apart from the untrained locality probe. Thresholds are the proposal's."""
import re, sys, time
from collections import Counter, defaultdict
from types import SimpleNamespace
import numpy as np, torch
from gen_branch3 import *
from train_branch3 import BATCH, build, locality, load_inputs, make_batch, now, random
from lock import compute_lock, JOB
from spent import Ledger

LIMIT, BIG = 65.0, 40
SY = ('if', 'else', 'pass', '>', '<num>', '<INDENT>', '<DEDENT>', '<NEWLINE>', 'not')
nan = float('nan')


def full(p):
    gold = {g['id']: g for g in map(json.loads, open(HERE / f'eval/{p}-gold.jsonl'))}
    return [{**r, **gold[r['id']]} for r in load_inputs(p)]


def features(r):
    raw = [t for t in tokenize.generate_tokens(io.StringIO(r['code']).readline) if t.type not in OMIT]
    layout = (tokenize.INDENT, tokenize.DEDENT, tokenize.NEWLINE)
    sy = [f'<{tokenize.tok_name[t.type]}>' if t.type in layout else '<num>' if t.type == tokenize.NUMBER else
          '<id>' if t.type == tokenize.NAME and t.string not in c2.INDEX else t.string for t in raw]
    gap, c, n = measure(r['code'], r['cond'], r['act'])           # full reader tokenization is compared in G1
    assert n == len(sy)
    i = c - gap
    a = i + 1
    b, d = a + n_tokens(r['cond']) - 1, c + n_tokens(r['act']) - 1
    mk = lambda s: ''.join(t[0] for t in s if t in ('if', 'else'))
    cnt = lambda s: [Counter(s)[z] for z in SY]
    B, M, A = sy[:c], sy[b:c], sy[d:]
    dep = lambda t: sy[:t].count('<INDENT>') - sy[:t].count('<DEDENT>')
    last = max(t for t in range(c) if sy[t] in ('if', 'else')) if c else 0
    one = dict(gap_if=c - i, gap_cond_end=c - b, **{f'gap_mod{q}': (c - i) % q for q in range(2, 9)},
               **{f'gap_end_mod{q}': (c - b) % q for q in range(2, 9)}, update_index=c, cond_index=i, length=len(sy),
               tokens_after=len(sy) - d, to_last_marker=c - last, relative_gap=round((c - i) / len(sy), 2),
               ifs_before_cond=B[:i].count('if'), elses_before_cond=B[:i].count('else'), cond_depth=dep(i), update_depth=dep(c),
               depth_difference=dep(c) - dep(i), ifs_between=M.count('if'), elses_between=M.count('else'), lines_between=M.count('<NEWLINE>'),
               ifs_before_update=B.count('if'), elses_before_update=B.count('else'), elses_after_update=A.count('else'),
               indents_before_update=B.count('<INDENT>'), dedents_before_update=B.count('<DEDENT>'), dedents_after_update=A.count('<DEDENT>'),
               nots_before_update=B.count('not'), if_total=sy.count('if'), cond_right=' '.join(sy[b:b + 3]), cond_right_5=' '.join(sy[b:b + 5]),
               cond_left=' '.join(sy[max(0, i - 3):i]), update_left=' '.join(sy[c - 3:c]), update_right=' '.join(sy[d:d + 3]))
    combo = dict(marker_order=mk(B) + '|' + mk(A), marker_order_from_cond=mk(M) + '|' + mk(A))
    return dict(one=one, combo=combo, count=np.array(cnt(B) + cnt(A) + [c, len(sy) - d], float),
                aware=np.array(cnt(sy[:i]) + cnt(M) + cnt(A) + [i, c - b, len(sy) - d], float), sy=tuple(sy), spans=[(a, b), (c, d)])


def balanced(hit, y):
    hit, y = np.asarray(hit, float), np.asarray(y)
    return round(100 * float(np.mean([hit[y == k].mean() for k in (-1, 1)])), 1)


def lookup(tr, ytr, sets):
    w = {k: 1 / np.sum(np.asarray(ytr) == k) for k in (-1, 1)}
    m = defaultdict(float)
    for f, y in zip(tr, ytr):
        m[f] += y * w[y]
    return {p: balanced([.5 if m.get(f, 0) == 0 else float((m[f] > 0) == (y > 0)) for f, y in zip(v, ys)], ys) for p, (v, ys) in sets.items()}


def threshold(v, y):
    """best (cut, side) for balanced accuracy"""
    v, y = np.asarray(v, float), np.asarray(y)
    best = (0, 0, 1)
    for cut in np.unique(v):
        a = (np.mean(v[y == 1] >= cut) + np.mean(v[y == -1] < cut)) / 2
        best = max(best, (max(a, 1 - a), float(cut), 1 if a >= .5 else -1))
    return best


def apply(cut, side, v, y):
    return balanced(((np.asarray(v, float) >= cut) == (side > 0)) == (np.asarray(y) > 0), y)


def ridge(X, y, sets):
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1
    q = lambda A: np.c_[(A - mu) / sd, np.ones(len(A))]
    A = q(X)
    yy = np.asarray(y, float) / np.array([np.sum(np.asarray(y) == k) for k in y]) * len(y) / 2
    W = np.array([len(y) / 2 / np.sum(np.asarray(y) == k) for k in y])
    w = np.linalg.solve((A * W[:, None]).T @ A + np.eye(A.shape[1]), A.T @ yy)
    return {p: balanced((q(B) @ w > 0) == (np.asarray(ys) > 0), ys) for p, (B, ys) in sets.items()}


def main(tick):
    G, T0 = {}, time.monotonic()
    data = {p: full(p) for p in GROUPS}
    quick = 'quick' in sys.argv                                 # generator development: fewer rows, nothing written
    if quick:
        data = {p: eval_rows(p) for p in GROUPS}
    data['train'] = train_stream(1200) if quick else load_train()
    F = {p: [features(r) for r in rows] for p, rows in data.items()}
    tick()
    for p in GROUPS if not quick else ():                       # larger fresh samples of the same distributions
        data['big ' + p] = [r for r in eval_rows(p, BIG, 990 + len(p))]
        F['big ' + p] = [features(r) for r in data['big ' + p]]
    tick()
    # G1
    bad = []
    for p in ('train', *GROUPS):
        for r, f in zip(data[p], F[p]):
            # every panel row and the first 400 training rows through the reader's own tokenization
            i, el = target_markers(r, SimpleNamespace(symbols=f['sy']), f['spans'])
            ok = len(f['sy']) <= MAX and ast_label(r['code'], r['act']) == r['label'] and f['sy'][i] == 'if'
            ok &= r['type'] != 'octet' or (f['spans'][1][0] > el) == (r['branch'] == 'else')
            if p != 'train' or int(r['id'][6:]) < 400:
                e = prep(r['code'])
                ok &= not e.unknown and tuple(e.symbols) == f['sy'] and token_spans(r, e) == f['spans']
            if not ok:
                bad.append(r['id'])
    keys = ('update_index', 'cond_index', 'length')
    rng_ = {k: [min(f['one'][k] for f in F['train']), max(f['one'][k] for f in F['train'])] for k in keys}
    out = {p: sum(not (lo <= f['one'][k] <= hi) for f in F[p] for k, (lo, hi) in rng_.items()) for p in GROUPS}
    med = {p: {t: [int(np.percentile([f['one']['gap_if'] for f, r in zip(F[p], data[p]) if (r['type'] == 'octet') == (t == 'octet')], q)) for q in (0, 25, 50, 75, 100)]
               for t in ('octet', 'none')} for p in ('train', *GROUPS)}
    G['G1'] = dict(passed=not bad and not any(out.values()), bad=len(bad), train_range=rng_, outside=out,
                   gap_quartiles=med, max_len={p: max(f['one']['length'] for f in F[p]) for p in ('train', *GROUPS)})
    # targets
    oc = {p: [k for k, r in enumerate(data[p]) if r['type'] == 'octet'] for p in F}
    al = {p: list(range(len(data[p]))) for p in F}
    T = dict(branch=(oc, lambda r: 1 if r['branch'] == 'then' else -1), label=(oc, lambda r: r['label']),
             none=(al, lambda r: 1 if r['type'] != 'octet' else -1))
    Y = {t: {p: [fn(data[p][k]) for k in ix[p]] for p in F} for t, (ix, fn) in T.items()}
    get = lambda t, p, h: [h(F[p][k]) for k in T[t][0][p]]
    # gap gate
    gp = {}
    for k in ('gap_if', 'gap_cond_end'):
        v = {p: get('none', p, lambda f: f['one'][k]) for p in F}
        _, cut, side = threshold(v['train'], Y['none']['train'])
        gp[k] = dict(cut=cut, none_when='above' if side > 0 else 'below', fitted_on_train={p: apply(cut, side, v[p], Y['none'][p]) for p in F},
                     fitted_on_the_panel_itself={p: round(100 * threshold(v[p], Y['none'][p])[0], 1) for p in F})
    must = ('train', *GROUPS)
    G['gap_gate'] = dict(passed=all(q[m][p] <= LIMIT for q in gp.values() for m in ('fitted_on_train', 'fitted_on_the_panel_itself') for p in must),
                         limit=LIMIT, metric='balanced accuracy, none against octet', **gp)
    tick()
    # branch-cue gate
    orders = sorted({f['combo']['marker_order'] for f in F['train']})
    one = lambda f: np.r_[f['count'], [f['combo']['marker_order'] == o for o in orders]]
    X = {p: np.array(get('branch', p, one), float) for p in F}
    yb = Y['branch']
    cue = dict(counts_linear=ridge(X['train'][:, :len(SY) * 2 + 2], yb['train'], {p: (X[p][:, :len(SY) * 2 + 2], yb[p]) for p in F}),
               counts_and_marker_order_linear=ridge(X['train'], yb['train'], {p: (X[p], yb[p]) for p in F}),
               marker_order_lookup=lookup(get('branch', 'train', lambda f: f['combo']['marker_order']), yb['train'],
                                          {p: (get('branch', p, lambda f: f['combo']['marker_order']), yb[p]) for p in F}))
    G['branch_cue_gate'] = dict(passed=all(q[p] <= LIMIT for q in cue.values() for p in must), limit=LIMIT, **cue)
    # everything else, reported
    rep = {}
    for t in T:
        S = lambda h: {p: (get(t, p, h), Y[t][p]) for p in F}
        res = {k: lookup(get(t, 'train', lambda f: f['one'][k]), Y[t]['train'], S(lambda f: f['one'][k])) for k in F['train'][0]['one']}
        res['marker_order_from_cond'] = lookup(get(t, 'train', lambda f: f['combo']['marker_order_from_cond']), Y[t]['train'], S(lambda f: f['combo']['marker_order_from_cond']))
        A = {p: np.array(get(t, p, lambda f: f['aware'])) for p in F}
        res['counts_before_between_after_linear'] = ridge(A['train'], Y[t]['train'], {p: (A[p], Y[t][p]) for p in F})
        B = {p: np.array(get(t, p, lambda f: f['count'])) for p in F}
        res['counts_before_after_linear'] = ridge(B['train'], Y[t]['train'], {p: (B[p], Y[t][p]) for p in F})
        rep[t] = res
    # the first two are combinations of several numbers, not single-number cues
    multi = ('marker_order_from_cond', 'counts_before_between_after_linear', 'counts_before_after_linear')
    top = lambda t, p, multi_ok: max(((q[p], k) for k, q in rep[t].items() if (k in multi) == multi_ok))
    G['strongest'] = {t: {p: dict(single=top(t, p, False), combined=top(t, p, True)) for p in F} for t in T}
    G['all_cues'] = rep
    tick()
    if quick:
        return G
    # G3, G4
    g3 = locality(build('N', 23401), data['near'][:2] + data['inter'][:2] + data['extra'][:2])
    G['G3'] = g3

    def collapse(code):
        c = code.split('(')[1].split(')')[0].split(', ')[2]
        fl = {f.format(c=c) for f in FILL}
        keep, ren = [l for l in code.splitlines() if l.strip() not in fl], {}
        return re.sub(r'[a-z]+', lambda q: q[0] if q[0] in c2.INDEX else ren.setdefault(q[0], f'n{len(ren)}'), '\n'.join(keep))
    ex_, co_ = {f['sy'] for f in F['train']}, {collapse(r['code']) for r in data['train']}
    sh = {p: dict(exact=round(100 * np.mean([F[p][k]['sy'] in ex_ for k in oc[p]]), 1),
                  collapsed=round(100 * np.mean([collapse(data[p][k]['code']) in co_ for k in oc[p]]), 1)) for p in GROUPS}
    G['G4'] = dict(passed=sh['inter']['exact'] == 0 and sh['extra']['exact'] == 0, seen_in_training=sh)
    tick()
    batch, spans, _ = make_batch(data['train'][:BATCH], random.Random(23401 * 7 + 1))
    with torch.no_grad():
        e = build('E', 23401).train()(batch, spans)['edge']
    json.dump(dict(c=float(e[e != 0].mean()), nonzero=int((e != 0).sum())), open(HERE / 'order_c.json', 'w'))
    G['order_c'] = float(e[e != 0].mean())
    G['all_passed'] = all(G[g]['passed'] for g in ('G1', 'G3', 'G4', 'gap_gate', 'branch_cue_gate'))
    G['seconds'], G['time'] = time.monotonic() - T0, now()
    s = json.dumps(G, indent=1, default=lambda o: o.item())
    s = re.sub(r'\[\s+([^\[\]{}]*?)\s+\]', lambda q: '[' + re.sub(r'\s+', ' ', q[1]) + ']', s)
    open(HERE / 'gates.json', 'w').write(s)
    return G


if __name__ == '__main__':
    L = Ledger(HERE / 'spent.json')
    with compute_lock(JOB + ' gates'), L.timed('gates3.py') as tick:
        if 'write' in sys.argv:
            write_panels()
            tick()
        G = main(tick)
    print(json.dumps({k: v for k, v in G.items() if k not in ('all_cues', 'strongest')}, default=lambda o: o.item()))
    for t, q in G['all_cues'].items():
        for k, v in sorted(q.items(), key=lambda z: -max(z[1].values()))[:9]:
            print(t, k, v)
