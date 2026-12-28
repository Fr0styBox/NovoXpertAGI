"""The primary arm once more on the application's journal: the served reader, elimination, two donors. No torch.

  python -B journal.py [--root DIR] [--seconds 20]      restartable, repeat until "rules left 0"

Relations are stored and confirmed as records. The background, the learned rule and every answer go through
the application's own teach and ask. Every checked answer is stored before the next donor is looked at, and
the elimination reads relations, rules and checked answers back from the journal. The journal holds the
donors that the graph asks about, the scored stories that need the rule, its own traps and the stories that
need no rule. It does not hold the whole panel, because the application reads its whole journal every time.
"""
import argparse, json, shutil, sys, time
from common import *
from adapters.readers.world_bridge import relations, store_reading
from core.orchestration.composition import rules
from core.orchestration.reader import Binding, Reading, ReadResult, Region
from core.orchestration.world import Key, World
from eliminate import BUDGET, hypotheses, seek
from learn import Checker

CHECKED = "learn02.checked-answer/1"


def must(result):
    if not result["ok"]:
        raise SystemExit(f"The application refused: {result}")
    return result


def build(path, stories, readings, background, source, reader):
    """Relations as proposals, each confirmed by its own record as `confirm` does, then the background rules."""
    with World(path) as world:
        for i in stories:
            r = Reading(i["id"], tuple(Binding(h, t, w, (0, len(i["text"]))) for h, w, t in readings[i["id"]]))
            stored = store_reading(world, OWNER, SCOPE, Region(i["id"], i["text"], SCOPE),
                                   ReadResult(*reader, r))
            if len(stored.keys) != len(r.bindings):
                raise SystemExit("A reading was not stored whole: " + i["id"])
            for n, key in enumerate(stored.keys):
                seen = Key(OWNER, "confirmation:" + CONFIRM_BY, "novoxpert.check/1", f"{i['id']}/{n}", 1)
                world.admit(seen, "observation", SCOPE, {"confirmed": key.text, "confirmed_by": CONFIRM_BY, "note": None},
                            {"provider": "person", "verifier": CONFIRM_BY}, "supported")
                world.promote(key, seen)
    for rule in background:
        must(app("teach", path, rule=rule, by=BASE_BY, reference=source[:400]))


class Graph:
    """Everything the elimination may see, read back from the journal."""
    def __init__(self, path):
        with World(path) as world:
            records = world.project(OWNER, SCOPE)["records"]
            self.table = {p: {r: "rule" for r in rs} for p, rs in rules(world, OWNER, SCOPE).items()}
            source, self.edges = {r["key"]: r["payload"].get("source") for r in records}, {}
            for e in relations(world, OWNER, SCOPE):
                self.edges.setdefault(source[e[3]], []).append(e)
        self.words = sorted({w for p, r in self.table.items() for w in (*p, *r)})
        self.checked = sorted((r["payload"]["order"], r["payload"]["story"], r["payload"]["answer"])
                              for r in records if r["payload"].get("schema") == CHECKED)


def learn(path, donors, checker):
    """Ask donor after donor until the journal supports exactly one rule."""
    graph = Graph(path)
    predictions = {d["id"]: p for d in donors if (p := hypotheses(graph.edges.get(d["id"], []), graph.table, graph.words, d["question"]))}
    got = seek([], 2)
    for n, donor in enumerate(list(predictions)[:BUDGET]):
        with World(path) as world:
            world.admit(Key(OWNER, "verifier:" + CHECKER_BY, CHECKED, donor, 1), "observation", SCOPE,
                        dict(schema=CHECKED, order=n, story=donor, answer=checker.story(donor)),
                        {"provider": "local-verifier", "verifier": CHECKER_BY}, "supported")
        got = seek([(story, predictions[story], said) for _, story, said in Graph(path).checked], 2)
        if got["lesson"]:
            break
    return got


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=str(HERE / "main"))
    p.add_argument("--seconds", type=float, default=20)
    a = p.parse_args()
    root, began = Path(a.root).resolve(), time.time()
    manifest, get = check_frozen(root), lambda f: load(root / "data" / f)
    items, gold, data, checker = get("items.json"), get("gold.json"), get("rules.json"), Checker(get("checker.json"))
    todo = [tuple(w) for w in data["withheld"] if not (root / "journal" / (name(w) + ".json")).exists()]
    if todo:
        with lock("learn02 journal", not manifest["stub"]):
            readings, done = load(root / "readings" / (SERVED + ".json")), 0
            words = sorted({w for r in data["rules"] for w in r})
            digest = sha(NT3 / "results/final/ergt_identity/seed_21101/checkpoint.pt")
            reader = ("fixture", "proposed", "stub", "fixture/stub", None) if manifest["stub"] else (
                "ergt", "proposed", "ergt_prediction", "ergt-nt3/study-path/" + digest[:12], "sha256:" + digest)
            for pair in todo:
                if time.time() - began > a.seconds:
                    break
                rest = [r for r in data["rules"] if r[:2] != list(pair)]
                table = {(x, y): {r: "rule"} for x, y, r in rest}
                donors = [i for i in items if i["group"] == "donor" and hypotheses(
                    [(*e, "r") for e in readings[i["id"]]], table, words, i["question"])][:BUDGET]
                scored = [i for i in items if i["group"] == "scored" 
                          and (name(pair) in (g := gold[i["id"]])["need"] or not g["need"] and g.get("trap_for", [name(pair)])[0] == name(pair))]
                needing = [i for i in scored if name(pair) in gold[i["id"]]["need"]]
                path = root / "journal" / (name(pair) + ".sqlite3")
                path.parent.mkdir(exist_ok=True)
                path.unlink(missing_ok=True)             # A half-made journal of an interrupted piece.
                build(path, donors + scored, readings, rest, data["source"], reader)
                asks = lambda those: {i["id"]: (lambda r: [r["status"], r["relation"]])(must(app("ask", path, question=i["question"], source=i["id"]))) for i in those}
                before, got = asks(scored), learn(path, donors, checker)
                if got["lesson"]:
                    must(app("teach", path, rule=got["lesson"], story=got["donor"], by=CHECKER_BY))
                after = asks(scored)
                if got["lesson"]:
                    must(app("withdraw", path, rule=got["lesson"][:2], by=CHECKER_BY))
                    if any(a != before[s] for s, a in asks(needing).items()):
                        raise SystemExit("Withdrawing the rule did not restore the answers: " + name(pair))
                save(root / "journal" / (name(pair) + ".json"), dict(got, before=before, after=after))
                done += 1
                print(name(pair), got["lesson"], len(donors), "donors", len(scored), "scored", f"{time.time() - began:.0f} s", flush=True)
            todo = todo[done:]
    print("rules left", len(todo))


if __name__ == "__main__":
    sys.exit(main())
