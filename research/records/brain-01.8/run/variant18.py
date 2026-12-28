"""End to end with another reading of the donors too: new forecasts, lessons, menus, questions, gates. python -B variant18.py B|J|B-fixed [folder sealed]
B-fixed keeps the endpoint menu of the main run (the same people pairs), so that a changed menu is not mistaken for a changed reading."""
from common18 import *
import study18, metrics18


def main(which, folder=HERE, sealed=BASE / "sealed"):
    folder, sealed = Path(folder), Path(sealed)
    to, arm = folder / ("end-" + which), which[0]
    to.mkdir()
    for f in ("items.json", "episodes.json", "registry.json", "siblings.json"):
        (to / f).write_bytes((folder / f).read_bytes())
    tell, lines, changed = readings(folder), [], 0
    for r in rows(folder / "panel.jsonl"):
        s = tell(r["id"])
        g, ev, mg = Reader(s, L.words, L.inverse).g[arm], {tuple(e): v for e, v in zip(r["edges"], r["evidence"])}, {tuple(e): v for e, v in zip(r["edges"], r["margins"])}
        changed += g != set(map(tuple, r["edges"]))
        e = sorted(g)
        lines.append(json.dumps(dict(r, edges=e, evidence=[ev.get(x, {}) for x in e], margins=[mg.get(x) for x in e])))
    (to / "panel.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    menu = folder if which.endswith("fixed") else None
    study18.lock(to, sealed, "lite", menu)
    study18.score(to, sealed, "lite", menu)
    metrics18.main(to, sealed, "lite")
    A, Z = load(folder / "locked.json")["episodes"], load(to / "locked.json")["episodes"]
    runs = lambda f: {(r["episode"], r["snapshot"]): r for r in rows(f / "runs.jsonl") if r["route"] == "strict" and r["first"] == "rank" and r["second"] is None and r["grade"] != "stress"}
    x, y = runs(folder), runs(to)
    same = [k for k in x if k in y]
    place = lambda E, n, u: u and [u.split(".")[0], *(E[n]["seen"]["where"].get(u, ["", "standard", ""])[1:])]
    first = lambda E, n, k: place(E, n, (E[n]["snapshots"][k]["plan"]["first"]["pick"] or {}).get("uid"))

    out = dict(stories_with_another_graph=changed, lessons=[len(x), len(y)], lessons_in_both=len(same), rules_changed=sum(x[k]["arms"]["U"]["lesson"] != y[k]["arms"]["U"]["lesson"] for k in same), first_question_changed=sum(first(A, *k) != first(Z, *k) for k in same), replies_used=[sum(len(r["arms"]["R"]["asked"]) for r in q.values()) for q in (x, y)],
               served_by_R_changed=sum(x[k]["serve"]["R"] != y[k]["serve"]["R"] for k in same), admissions={n: [sum(bool(s["rules"]) for s in E[n]["snapshots"].values()) for E in (A, Z)] for n in A}, attempts_that_changed_grade={n: sum(a.get("grade") != b.get("grade") for a, b in zip(A[n]["attempts"], Z[n]["attempts"])) for n in A})
    save(to / "compare.json", out)
    print(which, json.dumps(out))


if __name__ == "__main__":
    main(*sys.argv[1:])
