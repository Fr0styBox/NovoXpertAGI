"""Seed 02 invented data: one generator, one labeler, kit-compatible targets. Never runs snippet code.

The labeler generalises the kit's lab/calibration.py `graph` rule (same span kinds, same relations,
same link order). `self_test` proves it: with the kit's fixed spellings it reproduces the 36-row
Seed 01 panel byte for byte.

Sets
- train (seed 22101) and dev (seed 22102): invented identifier and field spellings from a syllable
  pool that excludes every kit spelling; forward field order and the `if k not in seen:` gate only;
  structural variety in initialisation, write order and an optional counter statement.
- s01: the unchanged Seed 01 panel (36 rows, groups 0-11).
- order: kit spellings, issuer_id mode, reversed field order, original gate (12 rows).
- flow: kit spellings of groups 0-7, every mode, `if k in seen: continue` gate, forward order (24 rows).
"""
from __future__ import annotations

import argparse
import ast
import builtins
import json
import keyword
import random
import sys
from hashlib import sha256
from pathlib import Path

KIT_LAB = Path(r"<WORK>\seed01\kit\NovoXpertAGI-Seed-01\lab")
KIT_NAMES = "row item msg event packet line order record entry unit token datum".split()
KIT_FIXED = dict(fn="process", param="rows", seen="seen", out="out", pos="pos", key="k")
A, B, C = ({"issuer": "oak", "id": 2}, {"issuer": "elm", "id": 2}, {"issuer": "oak", "id": 7})
PROBES = [[A], [A, A], [A, B], [B, A], [A, C], [A, B, A]]
MODES = ("id", "issuer_id", "none")
METHODS = ("add", "append", "extend", "update", "get", "pop", "insert", "remove", "discard",
           "setdefault", "items", "keys", "values", "copy", "clear")
EXCLUDED = set(KIT_NAMES) | set(KIT_FIXED.values()) | {"id", "issuer", "oak", "elm"} \
    | set(keyword.kwlist) | set(getattr(keyword, "softkwlist", [])) | set(dir(builtins)) | set(METHODS)
CONSONANTS, VOWELS = "bdfgklmnprstvz", "aeiou"


def graph(code):
    """Kit rule, generalised: the first `for` loop; writes found by method, not by position."""
    spans, relations = {}, []
    lines = code.splitlines(keepends=True)

    def mark(name, kind, node):
        start = sum(map(len, lines[:node.lineno - 1]))
        assert node.lineno == node.end_lineno and code.isascii()
        spans[name] = [kind, start + node.col_offset, start + node.end_col_offset]

    def link(src, rel, dst):
        relations.append([src, rel, dst])

    body = ast.parse(code).body[0].body
    loop = next(s for s in body if isinstance(s, ast.For))
    index, event = loop.target.elts
    key, branch = loop.body[:2]
    if len(branch.body) == 1 and isinstance(branch.body[0], ast.Continue):
        writes = loop.body[2:4]
    else:
        writes = branch.body
    method = {w.value.func.attr: w for w in writes}
    mark("i", "position", index)
    mark("r", "record", event)
    mark("k", "key", key.value)
    mark("g", "condition", branch.test)
    mark("w", "insert_key", method["add"].value)
    mark("a", "append_record", method["append"].value)
    parts = key.value.elts if isinstance(key.value, ast.Tuple) else [key.value]
    for n, part in enumerate(parts):
        if isinstance(part, ast.Subscript):
            source = "f" + str(n)
            mark(source, "field", part.slice)
            link("r", "provides", source)
        else:
            source = "i"
        link(source, "component_" + str(n), "k")
    link("k", "tested_by", "g")
    link("k", "stored_by", "w")
    link("r", "emitted_by", "a")
    link("g", "guards", "w")
    link("g", "guards", "a")
    return spans, relations


def render(n, mode, reverse=False, cont=False, init=0, swap=False, counter=None,
           fields=("issuer", "id")):
    """n: spellings fn, param, seen, out, pos, key, rec. fields: (issuer-like, id-like) literals."""
    names = {"id": [fields[1]], "issuer_id": [fields[0], fields[1]], "none": []}[mode]
    if reverse:
        names = list(reversed(names))
    parts = [f'{n["rec"]}["{f}"]' for f in names]
    expr = n["pos"] if not parts else parts[0] if len(parts) == 1 else "(" + ", ".join(parts) + ")"
    s, o = n["seen"], n["out"]
    init_line = [f"    {s}, {o} = set(), []\n", f"    {s} = set()\n    {o} = []\n",
                 f"    {o}, {s} = [], set()\n"][init]
    if counter:
        init_line += f"    {counter} = 0\n"
    gate = f"if {n['key']} in {s}:\n            continue" if cont else f"if {n['key']} not in {s}:"
    pad = " " * (8 if cont else 12)
    w, a = f"{pad}{s}.add({n['key']})\n", f"{pad}{o}.append({n['rec']})\n"
    tail = f"        {counter} += 1\n" if counter else ""
    code = (f"def {n['fn']}({n['param']}):\n{init_line}"
            f"    for {n['pos']}, {n['rec']} in enumerate({n['param']}):\n        {n['key']} = {expr}\n"
            f"        {gate}\n" + (a + w if swap else w + a) + tail + f"    return {o}\n")
    return code, names


def row(code, names, mode, group, split, partition):
    uid = sha256(code.encode()).hexdigest()[:20]
    spans, relations = graph(code)
    keys = list(names)
    checks = []
    for rows in (PROBES if set(keys) <= {"issuer", "id"} else []):
        kept = [i for i, r in enumerate(rows) if not keys or not any(
            all(r[f] == prev[f] for f in keys) for prev in rows[:i])]
        checks.append({"rows": rows, "kept_indices": kept})
    target = {"id": uid, "group": group, "partition": partition, "set": split,
              "spans": spans, "relations": relations,
              "events": [{"guard": "key_unseen", "effects": ["w", "a"], "dedup": mode,
                          "field_order": names, "reset": None}], "checks": checks}
    return {"id": uid, "code": code}, target


def word(rng, used):
    while True:
        w = "".join(rng.choice(CONSONANTS) + rng.choice(VOWELS) for _ in range(rng.choice((1, 2, 2, 3))))
        if rng.random() < 0.3:
            w += rng.choice(CONSONANTS)
        if w not in EXCLUDED and w not in used and w.isidentifier():
            used.add(w)
            return w


def invented(seed, count, split):
    rng = random.Random(seed)
    rows, seen_ids = [], set()
    while len(rows) < count:
        used = set()
        n = {k: word(rng, used) for k in ("fn", "param", "seen", "out", "pos", "key", "rec")}
        fields = (word(rng, used), word(rng, used))
        counter = word(rng, used) if rng.random() < 0.5 else None
        mode = rng.choice(MODES)
        code, names = render(n, mode, init=rng.randrange(3), swap=rng.random() < 0.5,
                             counter=counter, fields=fields)
        inp, tgt = row(code, names, mode, -1, split, "fit")
        if inp["id"] in seen_ids:
            continue
        seen_ids.add(inp["id"])
        rows.append((inp, tgt))
    return rows


def kit_row(group, mode, reverse, cont, split, partition):
    n = dict(KIT_FIXED, rec=KIT_NAMES[group])
    code, names = render(n, mode, reverse=reverse, cont=cont)
    return row(code, names, mode, group, split, partition)


def s01():
    out = [kit_row(g, m, g >= 8, g >= 8, "s01", "contrast" if g >= 8 else "fit")
           for g in range(12) for m in MODES]
    for inp, tgt in out:
        tgt["s01_split"] = ("trained", "renamed", "contrast")[tgt["group"] // 4]
    return out


def order_set():
    return [kit_row(g, "issuer_id", True, False, "order", "fit") for g in range(12)]


def flow_set():
    return [kit_row(g, m, False, True, "flow", "fit") for g in range(8) for m in MODES]  # 8-11 would repeat s01 contrast rows


def self_test():
    sys.path.insert(0, str(KIT_LAB))
    import calibration
    sys.path.pop(0)
    for g in range(12):
        for m in MODES:
            ki, kt = calibration.example(g, m)
            mi, mt = kit_row(g, m, g >= 8, g >= 8, "s01", "contrast" if g >= 8 else "fit")
            assert ki == mi, (g, m, "code")
            for k in ("id", "group", "partition", "spans", "relations", "events", "checks"):
                assert kt[k] == mt[k], (g, m, k)
    # Structural variants keep the graph identical up to offsets: same kinds, same relation labels.
    rng = random.Random(0)
    for _ in range(200):
        used = set()
        n = {k: word(rng, used) for k in ("fn", "param", "seen", "out", "pos", "key", "rec")}
        code, names = render(n, rng.choice(MODES), reverse=rng.random() < .5, cont=rng.random() < .5,
                             init=rng.randrange(3), swap=rng.random() < .5,
                             counter=word(rng, used) if rng.random() < .5 else None,
                             fields=(word(rng, used), word(rng, used)))
        spans, rel = graph(code)
        assert {v[0] for v in spans.values()} >= {"position", "record", "key", "condition",
                                                   "insert_key", "append_record"}
        for kind, s, e in spans.values():
            assert code[s:e].strip() == code[s:e] and s < e
    return "self-test ok: 36 kit rows reproduced byte for byte; 200 variants labelled"


def write(out_dir, name, rows):
    out_dir.mkdir(parents=True, exist_ok=True)
    for n, part in enumerate(("inputs", "targets")):
        with (out_dir / f"{name}-{part}.jsonl").open("x", encoding="utf-8", newline="\n") as f:
            for pair in sorted(rows, key=lambda p: p[0]["id"]):
                f.write(json.dumps(pair[n], sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--train", type=int, default=384)
    cli.add_argument("--dev", type=int, default=48)
    a = cli.parse_args()
    print(self_test())
    if a.out:
        train, dev = invented(22101, a.train, "train"), invented(22102, a.dev, "dev")
        overlap = {r[0]["id"] for r in train} & {r[0]["id"] for r in dev}
        assert not overlap
        evals = s01() + order_set() + flow_set()
        assert len({r[0]["id"] for r in dev + evals}) == len(dev + evals), "duplicate evaluation row"
        assert not ({r[0]["id"] for r in train} & {r[0]["id"] for r in evals})
        write(a.out, "train", train)
        write(a.out, "eval", dev + evals)
        print(json.dumps({"train": len(train), "dev": len(dev), "s01": 36, "order": 12, "flow": 24,
                          "eval_total": len(dev) + len(evals)}))
