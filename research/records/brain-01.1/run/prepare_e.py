"""Cases of the C/D/E test, PLAN-11 section 3. No reader, no torch. Needs signature.json. Refuses to run twice."""
from common import *

SEED = 73110001 if BASE == ROOT else 73090001      # the second one makes rehearsal cases
PATTERN = re.compile(r"\[[^\]]+\]|\w+|[^\w\s]")
CASES = [("d1", "donor", 4, "distractors", "T"), ("d2", "donor", 4, "distractors", "T"), ("d3", "donor", 4, "distractors", "T"),
         ("c1", "calibration", 4, "distractors", "T"), ("c2", "calibration", 4, "distractors", "T"),
         ("c3", "calibration", 4, "distractors", "T"), ("c4", "calibration", 4, "distractors", "T"),
         ("s1", "sealed", 4, "distractors", "clear"), ("s2", "sealed", 4, "distractors", "ambiguous"), ("s3", "sealed", 4, "distractors", "ambiguous"),
         ("s4", "sealed", 4, "distractors", "none"), ("s5", "sealed", 8, "distractors", "T"), ("s6", "sealed", 4, "unanswerable", "T"),
         ("f1", "fault", 4, "distractors", "T"), ("f2", "fault", 4, "distractors", "T")]


def main():
    if (RUN / "e-items.json").exists():
        raise SystemExit("Already prepared")
    K, G, rules, pool, names = resources()
    sig = load(RUN / "signature.json")
    key, T = sig["pool_key"], sig["template"]
    tmask = masked(T.replace("{A}", "[a]").replace("{B}", "[b]"))[0]
    with_t, without = {**pool, key: [T]}, {k: v for k, ts in pool.items() if (v := [t for t in ts if t != T])}
    used, sequences, items, labels = used_wordings(), set(), [], {}
    used |= {masked(r["text"]) for n in (0, 1) for r in load(RUN / f"dev-part{n}.json")} | {masked(r["text"]) for rs in load(RUN / "fg-items.json").values() for r in rs}
    words = {w for w in K.WORDS if "-" not in w}
    for ident, role, k, kind, want in CASES:
        g, tries = direct_generator(G, K)(without if want == "none" else with_t, names, rules, random.Random(f"{SEED}/{ident}")), 0
        while True:
            tries += 1
            row = g.story(k, "x", 0, kind)
            if not row or masked(row["story"]) in used:
                continue
            seq, sentences = tuple(ast.literal_eval(row["edge_types"])[:k]), SPLIT.split(row["story"])
            here = [n for n, s in enumerate(sentences) if masked(s) == (tmask,)]
            if seq in sequences or len(here) != (want != "none"):
                continue
            if here:
                tok = [[x if x[0] == "[" else x.lower() for x in PATTERN.findall(s)] for s in sentences]
                base = sum(map(len, tok[:here[0]]))
                a = base + next(i for i, x in enumerate(tok[here[0]]) if x in words)
                flat = [x for s in tok for x in s]
                close = sum(x[0] == "[" and 0 < abs(i - a) <= 8 for i, x in enumerate(flat))
                if want == "clear" and close != 2 or want == "ambiguous" and close < 3:
                    continue
            break
        used.add(masked(row["story"])); sequences.add(seq)
        genders, edges, ask = gold(row, K)
        items.append(dict(id=ident, role=role, k=k, kind=kind, text=row["story"], genders=genders, question=ask,
                          family="family-" + digest([SEED, ident])[:12], chain=digest(seq)[:16], built="own seed, own family"))
        labels[ident] = dict(edges=edges, target=row["target_text"] if row["answerable"] == "1" else None)
        print(ident, role, want, "draws", tries, flush=True)
    if len({i["chain"] for i in items}) != len(items) or len({i["family"] for i in items}) != len(items):
        raise SystemExit("Chains or families repeat")
    save(RUN / "e-items.json", items)
    for role in ("donor", "calibration", "sealed", "fault"):
        save(SEALED / f"e-labels-{role}.json", {i["id"]: labels[i["id"]] for i in items if i["role"] == role})


if __name__ == "__main__":
    main()
