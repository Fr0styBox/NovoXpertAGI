"""Branch Reader 02 row generator. Pure string templates; rows are never executed.

Uniform signature, position jitter, scope structures. A group = octet (4 COND x 2 branches, everything
else shared) + 2 `none` rows (after, other). Label = by formula, checked again by walking the AST.
"""
import ast, hashlib, json, random, sys
from functools import lru_cache
from itertools import product
from pathlib import Path

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]) + '/shared-code')
import codereader2 as c2

HERE = Path(__file__).resolve().parent
SEEDS = dict(train=44201, near=44202, far=44203, novel=44204)
GROUPS = dict(near=16, far=32, novel=32)
TRAIN_S = ('S0', 'S1', 'S2', 'S3')
STRUCT = dict(near=TRAIN_S, far=TRAIN_S, novel=('S1+S3', 'S2+S3', 'S4', 'S4+S1'))
S, V = 'bcdfgklmnprstvz', 'aeiou'
OPS = [('in', 0), ('not in', 0), ('in', 1), ('not in', 1)]
KINDS = dict(add='{s}.add({k})', write='{s}[{k}] = 1')
MAX = 128
FILL = ('{c} = {c} + 1', '{c} += 1', '{c} = -{c}', '{c} = -{c} + 1')      # 6, 4, 5, 7 tokens with newline
BOUNDS = dict(update=(46, 106), cond=(34, 92), length=(72, 128))         # test groups stay inside the training range


@lru_cache(None)
def prep(code):
    return c2.prepare('x', code)


def cond_text(op, neg, k, s):
    t = f'{k} {op} {s}'
    return f'not ({t})' if neg else t


def names(rng, n):
    out = []
    while len(out) < n:
        w = ''.join(rng.choice(S) + rng.choice(V) for _ in range(rng.choice((2, 3))))
        if w not in c2.INDEX and not any(w.startswith(o) or o.startswith(w) for o in out):
            out.append(w)
    return out


def ind(lines, n=1):
    return ['    ' * n + l for l in lines]


def block(cond, then, els):
    return [f'if {cond}:'] + ind(then) + ['else:'] + ind(els)


def render(g, op, neg, where, typ):
    """g holds everything shared by the octet. typ: octet | after | other."""
    f, xs, x, k, s, t, c, z = g['names']
    fl = [FILL[i].format(c=c) for i in g['fills']]
    U, V, D, B, Q, W = fl[:6], fl[6:12], fl[12:18], fl[18:20], fl[20:26], fl[26:32]
    BF = B[:g["b"]]
    act = KINDS[g['kind']].format(s=s, k=k)
    st, d, p, b = g['structure'].split('+'), g['d'], g['p'], g['b']
    dec = lambda a=('_',), e=('_',): block(cond_text(*g['decoy_form'], k, t),
                                          [f'{c} = 0'] if a == ('_',) else a, [f'{c} = 0'] if e == ('_',) else e)
    empty = dec() if 'S4' in st else ['pass']

    def place(fs):
        """update after the fillers fs (from the governing marker), optionally inside an inner block"""
        n = len(fs)
        if 'S3' not in st:
            return fs + [act] + BF
        r = min(g['inner_after'], n)
        body = fs[n - r:] + [act] + BF
        inner = block(f'{c} > 0', body, ['pass']) if g['inner_then'] else block(f'{c} > 0', ['pass'], body)
        return fs[:n - r] + inner
    A = []
    if typ == 'octet':
        T, E = (place(D[:d]), empty) if where == 'then' else (D[:p] + empty, place(D[p:d]))
    else:
        T, E = D[:p] + empty, W[:g['r']] + ['pass']
        if 'S3' in st:                                    # the inner block stays, without the update
            E = W[:g['r']] + block(f'{c} > 0', W[5:], ['pass'])
    pre, post = [], []
    if typ == 'after':
        A = Q[:g['q']] + [act] + BF
    if typ == 'other':
        upd = Q[:g['q']] + [act] + BF
        d_block = dec(upd) if where == 'then' else dec(e=upd)
        (pre if g['other_before'] else post).extend(d_block)
    if 'S1' in st and not (typ == 'other' and g['other_before']):
        pre += dec()
    if 'S2' in st and not (typ == 'other' and not g['other_before']):
        post += dec()
    cond = cond_text(op, neg, k, s)
    loop = [f"{k} = {x}['{z}']"] + V[:g['v']] + pre + block(cond, T, E) + post + A
    L = [f'def {f}({xs}, {s}, {t}, {c}):'] + ind(U[:g['u']]) + ind([f'for {x} in {xs}:']) + ind(loop, 2) + ind([f'return {s}'])
    return '\n'.join(L) + '\n', cond, act


def try_group(rng, split, gid, structure):
    far, test = split == 'far', split != 'train'
    d = rng.choice((5, 6) if far else (1, 2, 3))
    uv = rng.randint(0, 2 if test else 6)
    u = rng.randint(0, uv)
    q = rng.randint(1, d)
    g = dict(names=names(rng, 8), structure=structure, d=d, p=rng.randint(1, d - 3 if far else d),
             b=rng.choice((1, 2)), kind=rng.choice(('add', 'write')), u=u, v=uv - u, q=q, r=rng.randint(0, d - q),
             decoy_form=rng.choice(OPS), inner_then=rng.random() < .5, inner_after=rng.randint(0, 3),
             other_before=rng.random() < .5, fills=[rng.randrange(4) for _ in range(32)])
    rows = []

    def emit(typ, op, neg, where):
        code, cond, act = render(g, op, neg, where, typ)
        pres = (op == 'in') != bool(neg)
        label = 0 if typ != 'octet' else (1 if pres == (where == 'then') else -1)
        rows.append(dict(code=code, cond=cond, act=act, group=f'{split}{gid}', type=typ, op=op, neg=neg, branch=where,
                         **{a: g[a] for a in ('structure', 'd', 'p', 'b', 'kind', 'u', 'v')}, label=label, x=int(pres),
                         y=('then', 'else').index(where) if typ == 'octet' else 2))
    for (op, neg), where in product(OPS, ('then', 'else')):
        emit('octet', op, neg, where)
    emit('after', *rng.choice(OPS), 'after')
    emit('other', *rng.choice(OPS), rng.choice(('then', 'else')))
    try:
        ex = [prep(r['code']) for r in rows]
        (a, _), (up0, _) = token_spans(rows[0], ex[0])     # row 0 is (`in`, then); parity of its gap alternates
        if (up0 - a) % 2 != (gid // 4) % 2:
            return None
        if test:
            up = [token_spans(r, e)[1][0] for r, e in zip(rows, ex)]
            co = [token_spans(r, e)[0][0] for r, e in zip(rows, ex)]
            for v, (lo, hi) in ((up, BOUNDS['update']), (co, BOUNDS['cond']), ([len(e.ids) for e in ex], BOUNDS['length'])):
                if min(v) < lo or max(v) > hi:
                    return None
        return rows if max(len(e.ids) for e in ex) <= MAX else None
    except c2.cr.Unsupported as err:
        if str(err) != 'unsupported length':
            raise
        return None


def group(rng, split, gid, structure):
    while True:                                            # whole groups are resampled, so balance is kept
        rows = try_group(rng, split, gid, structure)
        if rows:
            return rows


def train_stream(n_rows):
    """Blocks of 4 groups, one per training structure, shuffled inside the block."""
    rng, rows, gid = random.Random(SEEDS['train']), [], 0
    while len(rows) < n_rows:
        blk = []
        for s in TRAIN_S:
            blk += group(rng, 'train', gid, s)
            gid += 1
        rng.shuffle(blk)
        rows += blk
    for i, r in enumerate(rows):
        r['id'] = f'train-{i}'
    return rows[:n_rows]


def eval_rows(split):
    rng = random.Random(SEEDS[split])
    rows = [r for g in range(GROUPS[split]) for r in group(rng, split, g, STRUCT[split][g % 4])]
    for i, r in enumerate(rows):
        r['id'] = hashlib.blake2b(f'02|{split}|{i}|{r["code"]}'.encode(), digest_size=12).hexdigest()
    return sorted(rows, key=lambda r: r['id'])


def ast_label(code, act):
    """Independent derivation. Can the update run when the key is present / absent? Other guards are free."""
    tree, want = ast.parse(code), ast.parse(act).body[0]
    target = ast.dump(want)
    if isinstance(want, ast.Expr):
        box, key = want.value.func.value.id, want.value.args[0].id
    else:
        box, key = want.targets[0].value.id, want.targets[0].slice.id

    def truth(e, present):
        if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.Not):
            v = truth(e.operand, present)
            return None if v is None else not v
        if isinstance(e, ast.Compare) and isinstance(e.ops[0], (ast.In, ast.NotIn)) and \
                (e.left.id, e.comparators[0].id) == (key, box):
            return present == isinstance(e.ops[0], ast.In)
        return None

    def can(body, present):
        for s in body:
            if ast.dump(s) == target:
                return True
            if isinstance(s, ast.If):
                v = truth(s.test, present)
                if (v is not False and can(s.body, present)) or (v is not True and can(s.orelse, present)):
                    return True
            elif isinstance(s, (ast.For, ast.FunctionDef)) and can(s.body, present):
                return True
        return False
    p, a = can(tree.body, True), can(tree.body, False)
    return 1 if p and not a else -1 if a and not p else 0


def token_spans(r, e):
    out = []
    for key, off in (('cond', 3), ('act', 0)):
        i = r['code'].index(('if ' if off else '') + r[key]) + off
        q = (i, i + len(r[key]))
        out.append(next((a, b) for a, b, c, d in e.spans if (c, d) == q))
    return out


INPUT = ('id', 'code', 'cond', 'act')
if __name__ == '__main__':
    (HERE / 'eval').mkdir(exist_ok=True)
    for split in GROUPS:
        rows = eval_rows(split)
        with open(HERE / f'eval/{split}-inputs.jsonl', 'w', encoding='utf-8', newline='\n') as f:
            f.writelines(json.dumps({k: r[k] for k in INPUT}) + '\n' for r in rows)
        with open(HERE / f'eval/{split}-gold.jsonl', 'w', encoding='utf-8', newline='\n') as f:
            f.writelines(json.dumps({k: v for k, v in r.items() if k not in INPUT[1:]}) + '\n' for r in rows)
        print(split, len(rows))
