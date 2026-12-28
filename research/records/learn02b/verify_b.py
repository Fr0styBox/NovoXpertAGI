"""Independent check of the panel. It imports the solver `answer` and nothing of the policy, `eliminate` or `panel`.

  python -B verify_b.py [--design]      exits 1 when any claim about the panel is false
"""
import argparse, itertools, json, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, "<WORK>/opt06/learn02")
sys.dont_write_bytecode = True
from common import APP, HERE as PART_A, load, nt3
from core.orchestration.composition import answer

HERE_B = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--design", action="store_true")
    a = p.parse_args()
    import prepare                                          # only for the study's own rule table
    K, _ = nt3()
    rules = prepare.background(K)[2]
    data = HERE_B / ("test" if a.design else "main") / "data"
    stories, gold, checker, panel = (load(data / f) for f in ("stories.json", "gold.json", "checker.json", "panel.json"))
    words = sorted({w for q, r in rules.items() for w in (*q, r)})
    full = {q: {r: "k"} for q, r in rules.items()}
    edges = {i: [(h, w, t, str(n)) for n, (h, w, t) in enumerate(g["relations"])] for i, g in gold.items()}
    ask = lambda i, table: (lambda x: (x.status, x.relation))(answer(edges[i], table, *stories[i]["question"]))
    wrong, note = [], []
    need = lambda ok, text: None if ok else wrong.append(text)

    for r, q in enumerate(panel["rules"]):
        pair, truth = tuple(q["pair"]), tuple(q["truth"])
        less = {k: v for k, v in full.items() if k != pair}
        donors = [i for i, g in gold.items() if g["rule"] == r and g["group"] == "donor"]
        says = defaultdict(dict)                            # brute force: every pair and every word, on every donor
        for i in donors:
            need(ask(i, less)[0] == "missing" and (ask(i, full) == ("answered", checker[i]["answer"]) or
                 i == q["stories"]["D"][0] and q["distractor"] == "another matter" and ask(i, full)[0] == "missing"), f"{i}: not an open, derivable donor")
            for b in itertools.product(words, repeat=2):
                if b not in less:
                    for w in words:
                        got = ask(i, {**less, b: {w: "h"}})
                        if got[0] == "answered":
                            says[i][(*b, w)] = got[1]

        def left(seen):
            """Rules that no checked story refutes, with the most stories explained."""
            score = Counter(h for i in seen for h, y in says[i].items() if y == checker[i]["answer"])
            bad = {h for i in seen for h, y in says[i].items() if y != checker[i]["answer"]}
            score = {h: n for h, n in score.items() if h not in bad}
            top = max(score.values(), default=0)
            return {h for h, n in score.items() if n == top}, top
        settles = lambda seen: left(seen)[1] >= 2 and len(left(seen)[0]) == 1 and left(seen)[0]
        splits = lambda i, alive: any(x in says[i] and y in says[i] and says[i][x] != says[i][y] for x, y in itertools.combinations(alive, 2))
        s = q["stories"]
        A, B, D = s["A"][0], s["B"][0], s["D"][0]
        for side, good, idle in (("E1", A, (B, D)), ("E2", B, (A, D))):
            alive, _ = left(s[side])
            need(len(alive) > 1 and truth in alive, f"{q['pair']} {side}: the state is not open")
            need(splits(good, alive) and settles([*s[side], good]) == {truth}, f"{q['pair']} {side}: the right question does not settle it")
            for i in idle:
                need(not splits(i, alive) and not settles([*s[side], i]), f"{q['pair']} {side}: another question helps too")
            rivals = alive - {truth}
            note.append(dict(rule="+".join(pair), side=side, alive=len(alive), admission="deductive" if all(h in says[good] for h in rivals) else "ranked"))
        need(settles([*s["E1"], A]) == {truth}, "the solved control is open")
        if "A2" in s:
            need(settles([*s["E1"], s["A2"][0]]) == {truth} == settles([*s["E1"], A, s["A2"][0]]), "the second support does not hold")
        need(stories[s["elsewhere"]]["scope"] != stories[A]["scope"], "the foreign donor has the same scope")
        sequence = lambda i: tuple(gold[i]["sequence"])
        need(not {sequence(i) for i in donors} & {sequence(i) for i in q["targets"]}, "a target repeats a donor's sequence")
        for i in q["targets"]:
            g, now, then = gold[i], ask(i, less), ask(i, full)
            need(i not in checker, f"{i}: the checker knows a target")
            need({"need": now[0] == "missing" and then == ("answered", g["target"]), "scope": now[0] == "missing" and stories[i]["scope"] != "kinship_text",
                  "reverse": now == then == ("answered", g["target"]) and pair[::-1] in set(zip(sequence(i), sequence(i)[1:])),
                  "noneed": now == then == ("answered", g["target"]), "trap": g["target"] is None and then[0] == "missing" and pair in set(zip(sequence(i), sequence(i)[1:]))}[g["group"]],
                 f"{i}: not a {g['group']} target")
        turns = [e for e in panel["episodes"] if e["rule"] == r and e["kind"] == "reversal"]
        for e in turns:
            need(e["wants"] == (A if e["side"] == "E1" else B) and {i for _, i in e["menu"]} == {A, B, D}, "an episode is mislabelled")
        firsts = sum(min(e["menu"])[1] == A for e in turns)
        need(firsts == len(turns) / 2 and len({tuple(i for _, i in e["menu"]) for e in turns if e["side"] == "E1"}) == 6, f"IDs or positions are not balanced: {firsts} of {len(turns)}")
    shown = {k for i in stories.values() for k in i}
    need(shown == {"text", "genders", "question", "scope", "k"}, f"a story shows more than it should: {shown}")
    print(json.dumps(dict(wrong=wrong, admissions=note, episodes=len(panel["episodes"]), targets=dict(Counter(g["group"] for g in gold.values())),
                          short=panel["short_of_targets"], skipped=panel["skipped"]), indent=1))
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
