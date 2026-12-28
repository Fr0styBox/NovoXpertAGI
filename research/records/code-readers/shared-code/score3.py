"""Score frozen XR predictions. Reads saved predictions, source text and targets. No AST, no model."""
import argparse, json, sys
from collections import Counter
from pathlib import Path


def load(p):
    return {r["id"]: r for r in map(json.loads, p.open(encoding="utf-8"))}


def canon(p):
    if p.get("abstain"): return None
    s = p["spans"]; return (frozenset(map(tuple, s.values())), frozenset((tuple(s[a]), r, tuple(s[b])) for a, r, b in p["relations"]))


def interpret(p, code):
    """Graph to rule from predicted items only. Returns (key fields, keep_first) or a refusal reason."""
    if p.get("abstain"): return None, "reader_abstained"
    s = p["spans"]; kinds = Counter(v[0] for v in s.values())
    for k in ("record", "key", "condition", "insert_key", "append_record"):
        if kinds[k] != 1: return None, "cardinality:" + k
    one = {v[0]: n for n, v in s.items() if v[0] not in ("field", "position")}
    rel = {(a, r, b) for a, r, b in p["relations"]}
    for t in ((one["key"], "tested_by", one["condition"]), (one["key"], "stored_by", one["insert_key"]),
              (one["record"], "emitted_by", one["append_record"])):
        if t not in rel: return None, "missing:" + t[1]
    g = {(b, r) for a, r, b in rel if r.startswith("guards")}
    sides = {r for _, r in g}
    if len(sides) != 1 or {b for b, _ in g} != {one["insert_key"], one["append_record"]}: return None, "control_effect"
    comp = {}
    for a, r, b in rel:
        if r.startswith("component_"):
            if r in comp or b != one["key"]: return None, "component"
            comp[r] = a
    if sorted(comp) != [f"component_{i}" for i in range(len(comp))] or not comp: return None, "component"
    src = [comp[k] for k in sorted(comp)]
    if [s[a][0] for a in src] == ["position"]: names = []
    else:
        names = []
        for a in src:
            if s[a][0] != "field" or (one["record"], "provides", a) not in rel: return None, "field"
            t = code[s[a][1]:s[a][2]]
            if len(t) < 3 or t[0] != '"' or t[-1] != '"': return None, "field"
            names.append(t[1:-1])
    return (names, sides == {"guards_unseen"}), "ok"


def simulate(rule, rows):
    names, keep = rule
    if any(f not in r for r in rows for f in names): return None
    seen, out = set(), []
    for i, r in enumerate(rows):
        k = tuple(r[f] for f in names) if names else i
        if (k not in seen) == keep: seen.add(k); out.append(i)
    return out


def score(data, pred):
    code = load(data / "eval-inputs.jsonl"); gold = load(data / "eval-targets.jsonl")
    P = {a: load(pred / f"{a}.jsonl") for a in ("intact", "disturbed", "restored")}
    out, rows = {}, {}
    for u, t in gold.items():
        name = t["set"] if t["set"] == "dev" else f"{t['set']}_{t['gate']}"
        o = out.setdefault(name, Counter()); p = P["intact"].get(u, {"abstain": True}); o["n"] += 1
        want = canon(t); got = canon(p)
        gc = {v for v in map(tuple, t["spans"].values()) if v[0] == "condition"}
        pc = set() if got is None else {v for v in got[0] if v[0] == "condition"}
        rule, why = interpret(p, code[u]["code"]); o["rule:" + why] += 1
        sim = rule is not None and all(simulate(rule, c["rows"]) == c["kept"] for c in t["checks"])
        r = dict(condition=pc == gc, spans=got is not None and got[0] == want[0], graph=got == want, probes=sim,
                 accepted_wrong=rule is not None and not sim, accepted_keep_first=rule is not None and rule[1] and not t["keep_first"],
                 effect=got is not None and {x for x in got[1] if x[1].startswith("guards")} == {x for x in want[1] if x[1].startswith("guards")})
        rows[u] = dict(set=name, base=t["base"], mode=t["mode"], keep_first=t["keep_first"], rule=why, **r)
        for k, v in r.items(): o[k] += v
        if got is not None:
            for x in want[1] - got[1]: o["miss:" + x[1]] += 1
            for x in got[1] - want[1]: o["extra:" + x[1]] += 1
            for x in want[0] - got[0]: o["miss_span:" + x[0]] += 1
            for x in got[0] - want[0]: o["extra_span:" + x[0]] += 1
        first = ("reader_abstained" if got is None else "span" if got[0] != want[0] else "relation" if got[1] != want[1] else "none")
        o["first_divergence:" + first] += 1
        d = canon(P["disturbed"].get(u, {"abstain": True})); o["disturbed_graph"] += d == want
        o["lost_by_disturbance"] += got == want and d != want; o["gained_by_disturbance"] += got != want and d == want
    restored = all(P["intact"][u] == P["restored"][u] for u in gold)
    screen = {}
    for f in "AB":
        c, k = out["challenge_" + f], out["counter_" + f]
        s = dict(condition=(c["condition"], 20, 24), graph=(c["graph"], 18, 24), probes=(c["probes"], 18, 24), opposite_accepted=(k["accepted_keep_first"], 0, 12))
        screen[f] = dict(values=s, passed=c["n"] == 24 and k["n"] == 12 and c["condition"] >= 20 and c["graph"] >= 18 and c["probes"] >= 18 and k["accepted_keep_first"] == 0)
    return dict(sets={k: dict(v) for k, v in sorted(out.items())}, screen=screen, restored_identical=restored), rows


if __name__ == "__main__":
    c = argparse.ArgumentParser(); c.add_argument("--data", type=Path, required=True); c.add_argument("--runs", type=Path, required=True); c.add_argument("--out", type=Path, required=True); a = c.parse_args()
    rep, allrows = {}, {}
    for d in sorted(a.runs.glob("pred-*")): rep[d.name[5:]], allrows[d.name[5:]] = score(a.data, d)
    pairs = {}
    for seed in ("22201", "22202"):
        x, y = allrows.get("single-A1-" + seed), allrows.get("diverse-A1-" + seed)
        if x and y:
            pairs[seed] = {s: {m: dict(gained=sum(y[u][m] and not x[u][m] for u in x if x[u]["set"] == s), lost=sum(x[u][m] and not y[u][m] for u in x if x[u]["set"] == s)) for m in ("condition", "effect", "graph", "probes", "accepted_wrong")} for s in sorted({r["set"] for r in x.values()})}
    need = [f"diverse-A1-{s}" for s in ("22201", "22202")]; ctl = [f"single-A1-{s}" for s in ("22201", "22202")]
    complete = all(n in rep for n in need + ctl)
    ok = lambda ns: complete and all(rep[n]["screen"][f]["passed"] for n in ns for f in "AB")
    verdict = "incomplete" if not complete else ("both_pass:diversity_not_shown_necessary" if ok(ctl) else "pass:supports_diversity_on_these_templates") if ok(need) else "fail:expensive_study_paused"
    a.out.write_text(json.dumps(dict(runs=rep, paired=pairs, verdict=verdict), indent=1), encoding="utf-8")
    a.out.with_suffix(".rows.json").write_text(json.dumps(allrows), encoding="utf-8")
    for n, r in rep.items(): print(n, {f: (r["screen"][f]["values"], r["screen"][f]["passed"]) for f in "AB"}, "dev", r["sets"]["dev"]["graph"])
    print(verdict)
