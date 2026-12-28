"""Confirm, teach the background, let the graph ask, teach one checked answer, ask again. No torch.

  python -B run.py worlds                     one confirmed journal per arm (restartable)
  python -B run.py cells [--seconds 90]       every arm x withheld rule, step by step; repeat until "left 0"

Every write and every scored answer goes through the application's confirm, teach, ask and withdraw.
The question comes from core.orchestration.composition.question, which no application command offers yet.
"""
import argparse, json, random, shutil, subprocess, sys, time
from collections import Counter
from common import *
from adapters.readers.world_bridge import relations, store_reading
from core.orchestration.composition import answer, question, rules
from core.orchestration.reader import Binding, Reading, ReadResult, Region
from core.orchestration.world import World
from read import expected_reader

BUDGET = 5                                                      # one question per donor story, at most five
CONTROL = ("son-in-law", "daughter", "granddaughter")           # true, absent from the table, never withheld
CONTROL_REFERENCE = "general kinship: a child of a child's spouse is a grandchild"


class Checker:
    """Answers one question about one donor story from that story's family record, and nothing else.

    It holds no composition table, no scored story and no answer to a story's question as such.
    """
    def __init__(self, records):
        self.records = records

    def __call__(self, donor, pair):
        if donor not in self.records:
            raise PermissionError("The checker has no record of " + donor)
        family = self.records[donor]
        cases = [(a, b, c, family[a][c]) for a in family for b in family[a] if family[a][b] == pair[0]
                 for c in family[b] if c != a and family[b][c] == pair[1]]
        found = {c[3] for c in cases}
        if not cases:
            return dict(status="no_case", result=None, cases=[])
        if len(found) > 1 or None in found:
            return dict(status="no_single_answer", result=None, cases=cases)
        return dict(status="answered", result=found.pop(), cases=cases)


def must(result, *also):
    if not result["ok"] and result.get("reason") not in also:
        raise SystemExit(f"The application refused: {result}")
    return result


# Confirmed journals ------------------------------------------------------------
def make_world(root, arm, items, gold):
    target = root / "worlds" / (arm + ".sqlite3")
    if target.exists():
        return
    target.parent.mkdir(exist_ok=True)
    part = target.with_suffix(".part")
    if arm == "gold_graph":                    # Gold relations, labelled as a fixture. No reader at all.
        with World(part) as world:             # Repeating this after an interruption stores nothing twice.
            for i in items:
                r = Reading(i["id"], tuple(Binding(h, t, w, (0, len(i["text"]))) for h, w, t in gold[i["id"]]["edges"]))
                store_reading(world, OWNER, SCOPE, Region(i["id"], i["text"], SCOPE),
                              ReadResult("fixture", "proposed", "gold_relations", "fixture/gold", None, r))
    elif not part.exists():
        temporary = part.with_suffix(".copy")
        shutil.copyfile(root / "readings.sqlite", temporary)
        temporary.replace(part)
    with World(part) as world:
        waiting = [(r["payload"], r["state"]) for r in world.project(OWNER, SCOPE)["records"] if "head" in r["payload"]]
    for p, state in waiting:
        triple = [p["head"], p["relation"], p["tail"]]
        if state == "proposed" and (arm == "as_read" or triple in gold[p["source"]]["edges"]):
            must(app("confirm", part, relation=triple, source=p["source"], by=CONFIRM_BY[arm]))
    part.replace(target)
    print("confirmed", arm, len(waiting), "relations stored", flush=True)


# Asking ------------------------------------------------------------------------
def ask_all(world, items):
    out = {}
    for i in items:
        if i["group"] != "donor":
            out[i["id"]] = must(app("ask", world, question=i["question"], source=i["id"]))
    return out


def ask_elsewhere(root, world, target):
    """The same questions in a new operating system process."""
    done = subprocess.run([sys.executable, "-B", str(HERE / "run.py"), "asks", "--root", str(root), "--world", str(world),
                           "--to", str(target)], capture_output=True, text=True)
    if done.returncode:
        raise SystemExit("The second process failed: " + done.stderr[-2000:])


def command_line(world, items):
    """The first two scored stories once more with the real command, to show that it is the same path."""
    out = {}
    for i in [i for i in items if i["group"] == "scored"][:2]:
        done = subprocess.run([sys.executable, "-B", str(APP / "applications/cli/v3.py"), "ask", "--world", str(world),
                               "--question", *i["question"], "--source", i["id"]], capture_output=True, text=True, cwd=APP)
        out[i["id"]] = json.loads(done.stdout)
    return out


# Questions ----------------------------------------------------------------------
class View:
    """What the graph holds at one moment: supported relations by story, and live rules."""
    def __init__(self, path):
        with World(path) as world:
            self.table = rules(world, OWNER, SCOPE)
            source = {r["key"]: r["payload"].get("source") for r in world.project(OWNER, SCOPE)["records"]}
            self.edges = {}
            for e in relations(world, OWNER, SCOPE):
                self.edges.setdefault(source[e[3]], []).append(e)
        self.words = sorted({e[1] for v in self.edges.values() for e in v}
                            | {w for p, r in self.table.items() for w in (*p, *r)})
        # Every pair of known words may be asked. Nothing narrows the choice to the right rule.
        self.pairs = [(a, b) for a in self.words for b in self.words]

    def adjacent(self, stories):
        """Unknown pairs of relations that follow each other in the given stories, with counts."""
        count = Counter()
        for s in stories:
            for h, r, m, _ in self.edges.get(s, ()):
                count.update((r, r2) for m2, r2, t, _ in self.edges[s] if m2 == m and t != h and (r, r2) not in self.table)
        return count

    def choices(self, item, donors):
        """Each policy's question, or None when the graph has an answer, a conflict or no chain at all.

        No chain means that a relation is missing, not a rule, so no rule question can follow.
        """
        edges = self.edges.get(item["id"], [])
        now = answer(edges, self.table, *item["question"])
        if now.status != "missing" or not now.missing:
            return None
        asked = question(edges, self.table, self.words, *item["question"], dict.fromkeys(self.pairs, item["id"]))
        top = lambda c: list(min(c, key=lambda p: (-c[p], p))) if c else None
        seen = self.adjacent(donors)
        return dict(candidates=[list(p) for p in now.missing], graph=asked and list(asked["missing"]),
                    record=asked, frequency_story=top(self.adjacent([item["id"]])),
                    frequency_journal=top({p: seen[p] for p in now.missing}))


def seek(policy, slots, checker):
    """One question per donor that could ask, in order, until the checker answers or the budget is spent."""
    asked = []
    for item, c in slots[:BUDGET]:
        pair = policy(c)
        reply = checker(item["id"], tuple(pair)) if pair else dict(status="no_question", result=None, cases=[])
        asked.append(dict(donor=item["id"], pair=pair, candidates=len(c["candidates"]), **reply))
        if reply["status"] == "answered":
            return dict(lesson=[*pair, reply["result"]], donor=item["id"], asked=asked)
    return dict(lesson=None, donor=None, asked=asked)


# One arm x one withheld rule ------------------------------------------------------
def cell(root, arm, pair, items, data, checker, tick):
    out = root / "out" / arm / name(pair)
    out.mkdir(parents=True, exist_ok=True)
    donors = [i for i in items if i["group"] == "donor"]
    scored = {i["id"] for i in items} - {i["id"] for i in donors}

    def step(file, action):
        if not (out / file).exists():
            tick()
            save(out / file, action())
        return load(out / file)

    def copy(source, target, change):
        """A changed journal appears under its name only when the change is complete."""
        if not (out / target).exists():
            tick()
            part = out / (target + ".part")
            shutil.copyfile(source, part)
            change(part)
            part.replace(out / target)
        return out / target

    def teach_background(world):
        for first, second, result in data["rules"]:
            if (first, second) != tuple(pair):
                must(app("teach", world, rule=[first, second, result], by=BASE_BY, reference=data["source"][:400]))

    base = copy(root / "worlds" / (arm + ".sqlite3"), "base.sqlite3", teach_background)
    before = step("before.json", lambda: ask_all(base, items))

    def look():
        view, ids = View(base), [d["id"] for d in donors]
        if tuple(pair) in view.table or len(view.table) != len(data["rules"]) - 1:
            raise SystemExit("The background is not the table minus one rule")
        return {i["id"]: dict(c, group=i["group"]) for i in items if (c := view.choices(i, ids))}
    choices = step("choices.json", look)
    slots = [(d, choices[d["id"]]) for d in donors if d["id"] in choices]

    def lessons():
        found = {p: seek(lambda c: c[p], slots, checker) for p in ("graph", "frequency_story", "frequency_journal")}
        draw, tally = random.Random(61224004), Counter()
        for _ in range(2000):
            got = seek(lambda c: draw.choice(c["candidates"]), slots, checker)
            tally["right" if got["lesson"] and got["lesson"][:2] == list(pair) else "other" if got["lesson"] else "none"] += 1
        # Diagnosis only: the harness names the pair. It measures transfer when the graph asked something else.
        assigned = next((dict(lesson=[*pair, r["result"]], donor=d["id"], asked=[]) for d in donors
                         if (r := checker(d["id"], tuple(pair)))["status"] == "answered"), dict(lesson=None, donor=None, asked=[]))
        return dict(found, random={k: v / 2000 for k, v in tally.items()}, assigned=assigned, donors_that_could_ask=len(slots))
    got = step("lessons.json", lessons)

    def episode(tag, lesson, donor):
        if donor in scored or donor not in checker.records:
            raise SystemExit("A lesson may come from a donor story only")
        learned = copy(base, tag + "-learned.sqlite3", lambda w: must(
            app("teach", w, rule=lesson, story=donor, by=CHECKER_BY)))
        step(tag + "-after.json", lambda: ask_all(learned, items))
        if not (out / (tag + "-restart.json")).exists():
            tick()
            ask_elsewhere(root, learned, out / (tag + "-restart.json"))
        step(tag + "-cli.json", lambda: command_line(learned, items))
        gone = copy(learned, tag + "-withdrawn.sqlite3", lambda w: must(app("withdraw", w, rule=lesson[:2], by=CHECKER_BY)))
        if not (out / (tag + "-withdrawn.json")).exists():
            tick()
            ask_elsewhere(root, gone, out / (tag + "-withdrawn.json"))

        def plain():
            """The same solver on a Python list and a dict. No journal, no graph."""
            view = View(base)
            table = {(a, b): {r: "rule"} for a, b, r in data["rules"] if (a, b) != tuple(pair)}
            more = {**table, tuple(lesson[:2]): {lesson[2]: "lesson"}}
            solve = lambda t: {i["id"]: (lambda x: [x.status, x.relation])(answer(view.edges.get(i["id"], []), t, *i["question"]))
                               for i in items if i["group"] != "donor"}
            return dict(before=solve(table), after=solve(more))
        step(tag + "-plain.json", plain)

    episodes = []
    if got["graph"]["lesson"]:
        episodes.append(("graph", got["graph"]))
    if got["assigned"]["lesson"] and got["assigned"]["lesson"] != got["graph"]["lesson"]:
        episodes.append(("assigned", got["assigned"]))
    for tag, g in episodes:
        episode(tag, g["lesson"], g["donor"])
    if episodes:
        lesson = episodes[0][1]["lesson"]
        other = copy(base, "scope.sqlite3", lambda w: must(app("teach", w, rule=lesson, by=CHECKER_BY, scope="another_scope",
                                                               reference="the same lesson, stored for another scope")))
        step("scope.json", lambda: ask_all(other, items))
    control = copy(base, "control.sqlite3", lambda w: must(app("teach", w, rule=list(CONTROL), by="control", reference=CONTROL_REFERENCE)))
    step("control.json", lambda: ask_all(control, items))
    save(out / "DONE.json", dict(episodes=[t for t, _ in episodes], answers=len(before)))


class Pause(Exception):
    pass


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=("worlds", "cells", "asks"))
    p.add_argument("--root", default=str(HERE / "main"))
    p.add_argument("--seconds", type=float, default=90)
    p.add_argument("--world")
    p.add_argument("--to")
    a = p.parse_args()
    root = Path(a.root).resolve()
    items = load(root / "data/items.json")
    if a.command == "asks":                     # Started by a cell, which holds the lock.
        return save(a.to, ask_all(a.world, items))
    manifest = check_frozen(root)
    unread = [i["id"] for i in items if not (root / "readings" / (i["id"] + ".json")).exists()]
    if unread:
        raise SystemExit(f"{len(unread)} stories are not read yet")
    expect = expected_reader(HOME, manifest["stub"])
    if {r["reader"] for i in items if (r := load(root / "readings" / (i["id"] + ".json")))["ok"]} != {expect}:
        raise SystemExit("The readings do not come from " + expect)
    gold, data = load(root / "data/gold.json"), load(root / "data/rules.json")
    checker = Checker(load(root / "data/checker.json"))
    began = time.time()

    def tick():
        if a.command == "cells" and a.seconds and time.time() - began > a.seconds:
            raise Pause
    with lock("learn01 " + a.command, not manifest["stub"]):
        for arm in ARMS:
            make_world(root, arm, items, gold)
        if a.command == "worlds":
            return
        todo = [(arm, tuple(w)) for w in data["withheld"] for arm in ARMS if not (root / "out" / arm / name(w) / "DONE.json").exists()]
        done = 0
        try:
            for arm, pair in todo:
                cell(root, arm, pair, items, data, checker, tick)
                done += 1
                print("done", arm, name(pair), f"{time.time() - began:.0f} s", flush=True)
        except Pause:
            pass
        print("cells left", len(todo) - done)


if __name__ == "__main__":
    main()
