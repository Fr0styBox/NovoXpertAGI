"""Branch Reader 01 row generator. Pure string templates; rows are never executed.

A group = octet (4 COND x 2 branches, shared names, d, p, b, kind) + 2 `none` rows (after, other).
label by formula: parity of (`not` count, branch); `ast_label` derives it again by walking the AST.
"""
import ast, hashlib, json, random, sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]) + '/shared-code')
import codereader2 as c2

HERE = Path(__file__).resolve().parent
SEEDS = dict(train=44101, near=44102, far=44103, kind=44104, fill=44105, decoy=44106)
GROUPS = dict(near=24, far=48, kind=12, fill=12, decoy=12)
S, V = 'bcdfgklmnprstvz', 'aeiou'
FORMS = {('in', 0): '{k} in {s}', ('not in', 0): '{k} not in {s}',
         ('in', 1): 'not ({k} in {s})', ('not in', 1): 'not ({k} not in {s})'}
KINDS = dict(add='{s}.add({k})', write='{s}[{k}] = 1', augment='{s}[{k}] += 1')
IND = '    '


def names(rng, n):
    out = []
    while len(out) < n:
        w = ''.join(rng.choice(S) + rng.choice(V) for _ in range(rng.choice((2, 3))))
        if w not in out and w not in c2.INDEX:
            out.append(w)
    return out


def row(nm, op, neg, where, d, p, b, kind, fill='c = c + 1', tested=None, decoy=False, q=0, r=0):
    """where: then | else | after. For `after`, d = p (then) + r (else) + q (loop body) fillers."""
    f, xs, x, k, s, t, c, z = nm
    fl = fill.replace('c', c)
    act = KINDS[kind].format(s=s, k=k)
    cond = FORMS[op, neg].format(k=k, s=tested or s)
    if where == 'then':
        T, E, A = [fl] * d + [act] + [fl] * b, ['pass'], []
    elif where == 'else':
        T, E, A = [fl] * p + ['pass'], [fl] * (d - p) + [act] + [fl] * b, []
    else:
        T, E, A = [fl] * p + ['pass'], [fl] * r + ['pass'], [fl] * q + [act] + [fl] * b
    args = f'{xs}, {s}, {t}, {c}' if tested else f'{xs}, {s}, {c}'
    L = [f'def {f}({args}):', IND + f'for {x} in {xs}:', IND * 2 + f"{k} = {x}['{z}']"]
    if decoy:
        L += [IND * 2 + f'if {c}:', IND * 3 + f'{c} = 0', IND * 2 + 'else:', IND * 3 + f'{c} = 0']
    L += [IND * 2 + f'if {cond}:'] + [IND * 3 + v for v in T] + [IND * 2 + 'else:'] + \
         [IND * 3 + v for v in E] + [IND * 2 + v for v in A] + [IND + f'return {s}']
    return '\n'.join(L) + '\n', cond, act


def group(rng, split, g):
    nm = names(rng, 8)
    far = split == 'far'
    d = rng.choice((5, 6, 7) if far else (1, 2, 3))
    p = rng.randint(1, d - 3 if far else d)          # far: d - p >= 3
    b = rng.choice((1, 2))
    kind = 'augment' if split == 'kind' else rng.choice(('add', 'write'))
    kw = dict(fill='c += 1' if split == 'fill' else 'c = c + 1', decoy=split == 'decoy')
    out = []

    def emit(typ, op, neg, where, code, cond, act):
        present_true = (op == 'in') != bool(neg)
        x = int(present_true)
        label = 0 if typ != 'octet' else (1 if present_true == (where == 'then') else -1)
        out.append(dict(code=code, cond=cond, act=act, group=f'{split}{g}', type=typ, op=op, neg=neg,
                        branch=where, d=d, p=p, b=b, kind=kind, label=label, x=x,
                        y=('then', 'else', 'after').index(where)))
    for (op, neg), where in product(FORMS, ('then', 'else')):
        emit('octet', op, neg, where, *row(nm, op, neg, where, d, p, b, kind, **kw))
    op, neg = rng.choice(list(FORMS))
    q = rng.randint(1, d)
    pa = rng.randint(0, d - q)
    emit('after', op, neg, 'after', *row(nm, op, neg, 'after', d, pa, b, kind, q=q, r=d - q - pa, **kw))
    op, neg = rng.choice(list(FORMS))
    where = rng.choice(('then', 'else'))
    emit('other', op, neg, where, *row(nm, op, neg, where, d, p, b, kind, tested=nm[5], **kw))
    return out


def train_stream(n_rows):
    """Fresh rows; blocks of 4 groups (40 rows) shuffled, so octet balance is exact per block."""
    rng = random.Random(SEEDS['train'])
    rows, g = [], 0
    while len(rows) < n_rows:
        block = []
        for _ in range(4):
            block += group(rng, 'train', g)
            g += 1
        rng.shuffle(block)
        rows += block
    for i, r in enumerate(rows):
        r['id'] = f'train-{i}'
    return rows[:n_rows]


def eval_rows(split):
    rng = random.Random(SEEDS[split])
    rows = [r for g in range(GROUPS[split]) for r in group(rng, split, g)]
    for i, r in enumerate(rows):
        r['id'] = hashlib.blake2b(f'{split}|{i}|{r["code"]}'.encode(), digest_size=12).hexdigest()
    return sorted(rows, key=lambda r: r['id'])


# ---- second, independent derivation of the label from the row text

def ast_label(code, act):
    tree = ast.parse(code)
    target = ast.dump(ast.parse(act).body[0])
    stmt = ast.parse(act).body[0]
    if isinstance(stmt, ast.Expr):
        box, key = stmt.value.func.value.id, stmt.value.args[0].id
    else:
        tgt = stmt.targets[0] if isinstance(stmt, ast.Assign) else stmt.target
        box, key = tgt.value.id, tgt.slice.id

    def truth(e, present):
        if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.Not):
            v = truth(e.operand, present)
            return None if v is None else not v
        if isinstance(e, ast.Compare) and len(e.ops) == 1 and isinstance(e.left, ast.Name) and \
                e.left.id == key and isinstance(e.comparators[0], ast.Name) and e.comparators[0].id == box:
            return present if isinstance(e.ops[0], ast.In) else not present
        return None

    def runs(body, present):
        """Set of possible outcomes: does the update run in this body?"""
        got = {False}
        for st in body:
            if ast.dump(st) == target:
                now = {True}
            elif isinstance(st, ast.If):
                v = truth(st.test, present)
                now = set()
                if v is not False:
                    now |= runs(st.body, present)
                if v is not True:
                    now |= runs(st.orelse, present)
            elif isinstance(st, (ast.For, ast.FunctionDef)):
                now = runs(st.body, present)
            else:
                now = {False}
            got = {a or b for a in got for b in now}
        return got
    p, a = runs(tree.body, True), runs(tree.body, False)
    return 1 if (p, a) == ({True}, {False}) else -1 if (p, a) == ({False}, {True}) else 0


# ---- spans, located as probe.py spans() does

def token_spans(r, e):
    out = []
    for key in ('cond', 'act'):
        off = 3 if key == 'cond' else 0
        i = r['code'].index(('if ' if off else '') + r[key]) + off
        q = (i, i + len(r[key]))
        out.append(next((a, b) for a, b, c, d in e.spans if (c, d) == q))
    return out


def marker_gap(e, span):
    """Smallest token distance from the update span to a token of an `if` line or `else` line."""
    best, i = 999, 0
    sy = e.symbols
    while i < len(sy):
        if sy[i] in ('if', 'else'):
            j = sy.index('<NEWLINE>', i)
            for t in range(i, j + 1):
                best = min(best, span[0] - t if t < span[0] else t - span[1] + 1)
            i = j
        i += 1
    return best


INPUT = ('id', 'code', 'cond', 'act')
if __name__ == '__main__':
    (HERE / 'eval').mkdir(exist_ok=True)
    for split in GROUPS:
        rows = eval_rows(split)
        with open(HERE / f'eval/{split}-inputs.jsonl', 'w', encoding='utf-8', newline='\n') as f:
            f.writelines(json.dumps({k: r[k] for k in INPUT}) + '\n' for r in rows)
        with open(HERE / f'eval/{split}-gold.jsonl', 'w', encoding='utf-8', newline='\n') as f:
            for r in rows:
                sp = token_spans(r, c2.prepare(r['id'], r['code']))
                gap = marker_gap(c2.prepare(r['id'], r['code']), sp[1])
                f.write(json.dumps({**{k: v for k, v in r.items() if k not in INPUT[1:]}, 'marker_gap': gap}) + '\n')
        print(split, len(rows))
