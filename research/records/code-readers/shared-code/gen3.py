"""XR data: paired single-form and diverse-form treatments over the same ordered base examples.

Only the gate text differs between treatments. Each base fixes names, fields, key mode, write order,
initialisation, optional counter and whether the effects run for an unseen key (keep-first) or for an
already seen key (opposite branch). Never runs snippet code. Offsets are Python str offsets, ASCII text."""
import argparse, ast, json, random, sys
from hashlib import sha256
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import gen as g2; sys.path.pop(0)

# text template, True if the condition is true for an UNSEEN key
GATES = {"nin": ("{k} not in {s}", True), "in": ("{k} in {s}", False),
         "not_in": ("not ({k} in {s})", True), "not_nin": ("not ({k} not in {s})", False)}
HELD = {"A": ("({k} in {s}) is False", True), "B": ("({k} not in {s}) == False", False)}
ALL = {**GATES, **HELD}
MODES = ("id", "issuer_id", "none")


def render(b, gate):
    n = b["names"]; key, seen, out, rec, pos = (n[x] for x in ("key", "seen", "out", "rec", "pos"))
    names = {"id": [b["fields"][1]], "issuer_id": list(b["fields"]), "none": []}[b["mode"]]
    parts = [f'{rec}["{f}"]' for f in names]
    expr = pos if not parts else parts[0] if len(parts) == 1 else "(" + ", ".join(parts) + ")"
    init = [f"    {seen}, {out} = set(), []\n", f"    {seen} = set()\n    {out} = []\n",
            f"    {out}, {seen} = [], set()\n"][b["init"]]
    if b["counter"]:
        init += f"    {b['counter']} = 0\n"
    text, true_if_unseen = ALL[gate]
    direct = true_if_unseen == b["keep_first"]          # effects in the then branch
    test = text.format(k=key, s=seen)
    pad = " " * (12 if direct else 8)
    w, a = f"{pad}{seen}.add({key})\n", f"{pad}{out}.append({rec})\n"
    tail = f"        {b['counter']} += 1\n" if b["counter"] else ""
    return (f"def {n['fn']}({n['param']}):\n{init}    for {pos}, {rec} in enumerate({n['param']}):\n"
            f"        {key} = {expr}\n        if {test}:\n" + ("" if direct else "            continue\n")
            + (a + w if b["swap"] else w + a) + tail + f"    return {out}\n"), names, test


def expected(b, names):
    """Independent of the graph: direct statement of what the function keeps, on six probe patterns."""
    f0, f1 = b["fields"]; A, B, C = {f0: "oak", f1: 2}, {f0: "elm", f1: 2}, {f0: "oak", f1: 7}
    out = []
    for rows in ([A], [A, A], [A, B], [B, A], [A, C], [A, B, A]):
        kept = []
        if b["keep_first"]:
            for i, r in enumerate(rows):
                if not names or all(any(r[f] != p[f] for f in names) for p in rows[:i]):
                    kept.append(i)
        out.append({"rows": rows, "kept": kept})
    return out


def row(b, gate, split, uid=None):
    code, names, test = render(b, gate)
    spans, rel = g2.graph(code)
    label = "guards_unseen" if b["keep_first"] else "guards_seen"
    rel = [[s, label if r == "guards" else r, d] for s, r, d in rel]
    _, s, e = spans["g"]; assert code[s:e] == test
    uid = uid or sha256(code.encode()).hexdigest()[:20]
    return {"id": uid, "code": code}, {"id": uid, "set": split, "gate": gate, "base": b["base"], "mode": b["mode"],
            "keep_first": b["keep_first"], "spans": spans, "relations": rel, "checks": expected(b, names)}


def bases(rng, cells, prefix, taken):
    out = []
    for mode, keep in cells:
        while True:
            used = set()
            n = {k: g2.word(rng, used) for k in ("fn", "param", "seen", "out", "pos", "key", "rec")}
            f = (g2.word(rng, used), g2.word(rng, used))
            fam = tuple(n.values()) + f
            if fam not in taken: break
        taken.add(fam)
        out.append(dict(base=f"{prefix}-{len(out):04d}", names=n, fields=f, mode=mode, keep_first=keep,
                        init=rng.randrange(3), swap=rng.random() < .5,
                        counter=g2.word(rng, used) if rng.random() < .5 else None))
    return out


def build():
    taken = set(); rng = random.Random(33101); gates = list(GATES)
    plan = [(m, k, g) for g in gates for m in MODES for k in (True, False) for _ in range(16)]   # 96 per gate
    rng.shuffle(plan)
    fit = bases(rng, [(m, k) for m, k, _ in plan], "fit", taken)
    single = [row(b, "nin", "train", b["base"]) for b in fit]
    diverse = [row(b, g, "train", b["base"]) for b, (_, _, g) in zip(fit, plan)]
    rng = random.Random(33102)
    cells = [(m, k, g) for g in gates for m in MODES for k in (True, False) for _ in range(2)]    # 48 rows
    dev = [row(b, g, "dev") for b, (_, _, g) in zip(bases(rng, [(m, k) for m, k, _ in cells], "dev", taken), cells)]
    ev = list(dev)
    for form, seed in (("A", 33103), ("B", 33104)):
        pos = bases(random.Random(seed), [(m, True) for m in MODES for _ in range(8)], "ch" + form, taken)
        ev += [row(b, form, "challenge") for b in pos]
        ev += [row(dict(b, keep_first=False), form, "counter") for m in MODES for b in [x for x in pos if x["mode"] == m][:4]]
    return single, diverse, ev


def write(d, name, rows):
    d.mkdir(parents=True, exist_ok=True)
    for i, part in enumerate(("inputs", "targets")):
        with (d / f"{name}-{part}.jsonl").open("x", encoding="utf-8", newline="\n") as f:
            for r in sorted(rows, key=lambda r: r[0]["id"]):
                f.write(json.dumps(r[i], sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    c = argparse.ArgumentParser(); c.add_argument("--out", type=Path, required=True); a = c.parse_args()
    single, diverse, ev = build()
    assert len(ev) == 48 + 72 and len({r[0]["id"] for r in ev}) == 120
    codes = {r[0]["code"] for r in single + diverse}; assert not codes & {r[0]["code"] for r in ev}
    write(a.out / "single", "train", single); write(a.out / "diverse", "train", diverse); write(a.out / "eval", "eval", ev)
    print(json.dumps(dict(train=len(single), eval=len(ev), changed_rows=sum(x[0]["code"] != y[0]["code"] for x, y in zip(single, diverse)))))
