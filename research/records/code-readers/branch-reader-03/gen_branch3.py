"""Branch Reader 03 row generator. Pure string templates; rows are never executed.

Every octet row contains the same three `if` blocks: outer P, inner Q (holds the update), closed decoy V.
The branch is changed ONLY by swapping which of P and Q carries the target condition, so `then` and `else`
rows of an octet have the same skeleton, fillers, marker order and token counts around the update.
  X: if P: e  else: f1; if Q: [update path] else: pass      target Q -> then, target P -> else
  Y: if P: f1; if Q: e  else: [update path]   else: pass    target P -> then, target Q -> else
  update path = d fillers, the update, b fillers. e = 1 or 2 fillers, f1 = 1. V stands in the path after the first filler (`in`) or before P (`pre`).
A group = octet (4 COND x 2 branches) + 2 `none` rows (after, other) whose condition-to-update gap is
redrawn to match an octet row of the same group and condition form: `after` the nearer
branch, `other` the farther one.
"""
import ast, hashlib, io, json, random, sys, tokenize
from functools import lru_cache
from itertools import product
from pathlib import Path

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]) + '/shared-code')
import codereader2 as c2

HERE = Path(__file__).resolve().parent
SEEDS = dict(train=45301, near=45302, inter=45303, extra=45304)
GROUPS = dict(near=16, inter=24, extra=24)
DS = dict(train=(1, 2, 3, 5), near=(1, 2, 3, 5), inter=(4,), extra=(6,))
STRUCT = ('X+in', 'Y+in', 'X+pre', 'Y+pre')
S, V = 'bcdfgklmnprstvz', 'aeiou'
OPS = [('in', 0), ('not in', 0), ('in', 1), ('not in', 1)]
KINDS = dict(add='{s}.add({k})', write='{s}[{k}] = 1')
MAX = 128
# 3, 4, 5, 6, 8 tokens with newline. The spread keeps the gap from telling the branch: with 4 to 6 tokens it gave 73% on extra
FILL = ('-{c}', '{c} += 1', '{c} = -{c}', '{c} = {c} + 1', '{c} = {c} + 1 + 1')
LIMITS = dict(update=(70, 104), cond=(14, 81), length=95)
CANDIDATES = 60                                               # layouts drawn per `none` row, best gap match kept


@lru_cache(8192)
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


def ind(lines):
    return ['    ' + l for l in lines]


def block(cond, then, els=None):
    return [f'if {cond}:'] + ind(then) + ([] if els is None else ['else:'] + ind(els))


def nest(shape, P, Q, e, f1, path):
    if shape == 'X':
        return block(P, e, f1 + block(Q, path, ['pass']))
    return block(P, f1 + block(Q, e, path), ['pass'])


def finish(g, u, body, cond, act):
    f, s, t, c, k = g['names']
    L = [f'def {f}({s}, {t}, {c}, {k}):'] + ind([x.format(c=c) for x in g['lead'][:u]] + body + [f'return {s}'])
    return '\n'.join(L) + '\n', cond, act


def octet_row(g, op, neg, where):
    f, s, t, c, k = g['names']
    F = [x.format(c=c) for x in g['fill']]
    act, T, D = KINDS[g['kind']].format(s=s, k=k), cond_text(op, neg, k, s), cond_text(*g['decoy'], k, t)
    d, r = g['d'], g['r']
    v = block(g['vcond'].format(c=c, k=k, t=t), [F[2]], ['pass'])
    pre, v = (v, []) if g['place'] == 'pre' else ([], v)
    path = F[4:4 + r] + v + F[4 + r:4 + d] + [act] + F[14:14 + g['b']]
    P, Q = (D, T) if (g['shape'] == 'X') == (where == 'then') else (T, D)
    return finish(g, g['u'], pre + nest(g['shape'], P, Q, [F[0], F[3]][:g['e']], [F[1]], path), T, act)


def none_layout(rng, g, typ, T):
    """One random layout in which the target block is closed before the update."""
    f, s, t, c, k = g['names']
    fl = lambda n: [rng.choice(FILL).format(c=c) for _ in range(n)]
    act, D = KINDS[g['kind']].format(s=s, k=k), cond_text(*g['decoy'], k, t)
    E = g['vcond'].format(c=c, k=k, t=t)
    shut = block(T, fl(1), ['pass'] if rng.random() < .5 else fl(1))
    path = fl(rng.randint(1, 8)) + [act] + fl(g['b'])
    pre, mid = [], fl(1)
    if typ == 'after':
        path = fl(rng.randint(0, 2)) + shut + path
    elif rng.random() < .5:
        mid = mid + shut + fl(rng.randint(0, 1))
    else:
        pre = shut + fl(rng.randint(0, 2))
    body = pre + nest(rng.choice('XY'), D, E, fl(g['e']), mid, path)
    return finish(g, rng.randint(0, len(g['lead'])), body, T, act)


def token_spans(r, e):
    out = []
    for key, off in (('cond', 3), ('act', 0)):
        i = r['code'].index(('if ' if off else '') + r[key]) + off
        q = (i, i + len(r[key]))
        out.append(next((a, b) for a, b, c, d in e.spans if (c, d) == q))
    return out


OMIT = c2.cr.OMIT


@lru_cache(8192)
def n_tokens(line):
    """tokens of one stripped line, its NEWLINE included, INDENT and DEDENT not"""
    return sum(t.type not in OMIT for t in tokenize.generate_tokens(io.StringIO(line + '\n').readline))


@lru_cache(8192)
def head_tokens(line):
    # `if x:` and `else:` alone do not tokenize on every version, so they get a body on the same line
    return n_tokens(line + ' pass') - 1 if line.startswith(('if ', 'def ')) else 3


def measure(code, cond, act):
    """(gap from the target `if` to the update, update index, length), or None if too long. Counted line by line;
    gate G1 compares it with the real tokenizer on every row."""
    n, level, at = 0, 0, {}
    for l in code.splitlines():
        s = l.strip()
        q = (len(l) - len(s)) // 4
        n, level = n + abs(q - level), q
        if s in (f'if {cond}:', act):
            at[s] = n
        n += head_tokens(s) if s.endswith(':') else n_tokens(s)
    n += level
    return (at[act] - at[f'if {cond}:'], at[act], n) if n <= MAX else None


def try_group(rng, split, gid, structure):
    ds = DS[split]
    d = ds[gid // 4 % len(ds)] if split != 'train' else rng.choice(ds)
    shape, place = structure.split('+')
    lead = [rng.choice(FILL) for _ in range(6 if split == 'train' else 2)]
    g = dict(names=names(rng, 5), shape=shape, place=place, d=d, r=rng.randint(1, d), b=rng.choice((1, 2)),
             kind=rng.choice(('add', 'write')), lead=lead, u=rng.randint(0, len(lead)), decoy=rng.choice(OPS),
             vcond=rng.choice(('{c} > 0', '{k} in {t}', '{k} not in {t}')), fill=[rng.choice(FILL) for _ in range(16)], e=rng.choice((1, 2)))
    rows = []

    def emit(typ, op, neg, where, made):
        code, cond, act = made
        pres = (op == 'in') != bool(neg)
        label = 0 if typ != 'octet' else (1 if pres == (where == 'then') else -1)
        rows.append(dict(code=code, cond=cond, act=act, group=f'{split}{gid}', type=typ, op=op, neg=neg, branch=where,
                         structure=structure, d=d, r=g['r'], b=g['b'], kind=g['kind'], u=g['u'],
                         target='' if typ != 'octet' else 'inner' if (shape == 'X') == (where == 'then') else 'outer',
                         label=label, x=int(pres), y=('then', 'else').index(where) if typ == 'octet' else 2))
    seen = {}
    for (op, neg), where in product(OPS, ('then', 'else')):
        made = octet_row(g, op, neg, where)
        m = measure(*made)
        if m is None:
            return None
        seen.setdefault((op, neg), []).append(m)
        emit('octet', op, neg, where, made)
    for typ in ('after', 'other'):
        op, neg = rng.choice(OPS)
        want = sorted(seen[op, neg])[typ == 'other']            # same condition form; `other` can only be far
        best = None
        for _ in range(CANDIDATES):
            made = none_layout(rng, g, typ, cond_text(op, neg, *[g['names'][i] for i in (4, 1)]))
            m = measure(*made)
            if m:
                cost = 6 * abs(m[0] - want[0]) + abs(m[1] - want[1]) + abs(m[2] - want[2]) / 2
                if best is None or cost < best[0]:
                    best = cost, made
        if best is None:
            return None
        seen.setdefault('none', []).append(measure(*best[1]))
        emit(typ, op, neg, typ, best[1])
    if split != 'train':                                       # test rows stay inside the training range, gate G1
        for gap, u, n in sum(seen.values(), []):
            if not (LIMITS['update'][0] <= u <= LIMITS['update'][1] and LIMITS['cond'][0] <= u - gap <= LIMITS['cond'][1] and n >= LIMITS['length']):
                return None
    return rows


def group(rng, split, gid, structure):
    while True:                                            # whole groups are resampled, so balance is kept
        rows = try_group(rng, split, gid, structure)
        if rows:
            return rows


def train_stream(n_rows, seed=None):
    """Blocks of 4 groups, one per structure, shuffled inside the block."""
    rng, rows, gid = random.Random(SEEDS['train'] if seed is None else seed), [], 0
    while len(rows) < n_rows:
        blk = []
        for s in STRUCT:
            blk += group(rng, 'train', gid, s)
            gid += 1
        rng.shuffle(blk)
        rows += blk
    for i, r in enumerate(rows):
        r['id'] = f'train-{i}'
    return rows[:n_rows]


def eval_rows(split, n_groups=None, seed=None):
    rng = random.Random(SEEDS[split] if seed is None else seed)
    rows = [r for g in range(n_groups or GROUPS[split]) for r in group(rng, split, g, STRUCT[g % 4])]
    for i, r in enumerate(rows):
        r['id'] = hashlib.blake2b(f'03|{split}|{i}|{r["code"]}'.encode(), digest_size=12).hexdigest()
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


def target_markers(r, e, spans=None):
    """token index of the target `if` and of its own `else` (matching indent)"""
    (a, b), _ = spans or token_spans(r, e)
    depth, t, sy = 0, b, e.symbols
    while True:
        t += 1
        depth += (sy[t] == '<INDENT>') - (sy[t] == '<DEDENT>')
        if sy[t] == 'else' and depth == 0:
            return a - 1, t


INPUT = ('id', 'code', 'cond', 'act')


TRAIN_ROWS = 5600                                             # 700 steps x batch 8


def load_train():
    """The training rows, written once by write_panels so that a fit does not pay for generating them."""
    return [json.loads(l) for l in open(HERE / 'eval/train-rows.jsonl', encoding='utf-8')]


def write_panels():
    (HERE / 'eval').mkdir(exist_ok=True)
    with open(HERE / 'eval/train-rows.jsonl', 'w', encoding='utf-8', newline='\n') as f:
        f.writelines(json.dumps(r) + '\n' for r in train_stream(TRAIN_ROWS))
    for split in GROUPS:
        rows = eval_rows(split)
        with open(HERE / f'eval/{split}-inputs.jsonl', 'w', encoding='utf-8', newline='\n') as f:
            f.writelines(json.dumps({k: r[k] for k in INPUT}) + '\n' for r in rows)
        with open(HERE / f'eval/{split}-gold.jsonl', 'w', encoding='utf-8', newline='\n') as f:
            f.writelines(json.dumps({k: v for k, v in r.items() if k not in INPUT[1:]}) + '\n' for r in rows)
        print(split, len(rows))


if __name__ == '__main__':
    write_panels()
