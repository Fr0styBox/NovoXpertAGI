import json, torch, random
from gen_branch import *
from branch_reader import *

def t_labels():
    n = 0
    for rows in [train_stream(800)] + [eval_rows(s) for s in GROUPS]:
        for r in rows:
            assert ast_label(r['code'], r['act']) == r['label'], r
            n += 1
        for g in {r['group'] for r in rows if sum(q['group'] == r['group'] for q in rows) == 10}:
            L = [r['label'] for r in rows if r['group'] == g]
            assert (L.count(1), L.count(-1), L.count(0)) == (4, 4, 2)
    print('label parity ok', n)

def t_spans():
    for s in GROUPS:
        for r in eval_rows(s):
            e = c2.prepare(r['id'], r['code'])
            (a, b), (c, d) = token_spans(r, e)
            assert e.symbols[a - 1] == 'if' and e.symbols[b] == ':' and e.symbols[c - 1] in ('<NEWLINE>', '<INDENT>', '<DEDENT>') and e.symbols[d] == '<NEWLINE>'
            assert e.symbols[c - 1] != '<DEDENT>' and len(e.ids) <= 128 and e.unknown == 0
            between = r['code'][r['code'].index('if ' + r['cond']):r['code'].index(r['act'])]
            assert between.count('+') == r['d'], r
    print('spans and distances ok')

def t_edges():
    rows = train_stream(8)
    batch, spans, ex = make_batch(rows)
    for mode in 'END':
        torch.manual_seed(5)
        m = BranchReader(mode, 0.25).eval()
        with torch.no_grad():
            o = m(batch, spans)
        e, v = o['edge'], batch['valid']
        if mode == 'E': assert torch.equal(e, o['state']['world_edge_weight']) and (e != 0).any()
        if mode == 'N': assert not e.any()
        if mode == 'D':
            i, j = 5, 2
            assert (e[:, :, i, j] == .25).all() and not e[:, :, j, i].any() and not e[:, :, i, i].any()
            n = len(ex[0].ids)
            assert float(e[0, 0].sum()) == .25 * n * (n - 1) / 2
        if mode in 'EN':   # h equals CodeReader2.heads' own h
            torch.manual_seed(5)
            base = c2.CodeReader2('identity', mode == 'E').eval()
            cap = {}
            base.norm.register_forward_hook(lambda a, i, o: cap.__setitem__('h', o))
            with torch.no_grad(): base(batch)
            assert torch.equal(cap['h'] * v[..., None], o['h'])
        with torch.no_grad():
            b1, s1, _ = make_batch(rows[:1])
            print(mode, 'params', c2.parameter_count(m), 'padding diff', float((m(b1, s1)['main'][0] - o['main'][0]).abs().max()))
    print('edges ok')
t_labels(); t_spans(); t_edges()
for r in train_stream(40)[:3]: print(r['code'], r['type'], r['label'])
