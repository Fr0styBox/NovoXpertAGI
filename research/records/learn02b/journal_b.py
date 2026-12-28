"""The state-aware arm on the application's journal, with a new process for every step. No torch.

  python -B journal_b.py [--design] [--seconds 100]        restartable, repeat until "left 0"

  choose  reads the journal, writes the question record, exits. No checker is loaded.
  (the runner hands over exactly the one checked answer that the record asks for)
  admit   a new process recomputes from the journal and teaches the rule only if it is justified. It also takes back a
          rule that the live observations no longer justify: the journal itself does not pass a withdrawal on.
  ask     a new process answers the targets through the application. No checker is loaded.
"""
import argparse, shutil, subprocess, sys, time
from policy import *
from panel import HERE_B, OTHER, check, folder
import journal as part_a
from core.orchestration.composition import rules
from core.orchestration.world import Key, World, digest

QUESTION = "learn02b.question/1"


def deliver(path, story, said, order, why):
    with World(path) as world:
        return world.admit(Key(OWNER, "verifier:" + CHECKER_BY, part_a.CHECKED, story, 1), "observation", SCOPE,
                           dict(schema=part_a.CHECKED, order=order, story=story, answer=said, asked_by=why),
                           {"provider": "local-verifier", "verifier": CHECKER_BY}, "supported").outcome


def state(path, public, menu, budget):
    """The policy's input, read back from the journal. `public` holds questions and scopes, never answers."""
    graph = part_a.Graph(path)
    story = lambda i, alias=None: dict(id=alias, scope=public[i]["scope"], relations=[list(e[:3]) for e in graph.edges.get(i, [])], question=public[i]["question"])
    table = {p: r for p, r in graph.table.items() if not taught(path).get(p)}
    return dict(scope=SCOPE, table=table, words=graph.words, budget=budget, menu=[story(i, a) for a, i in menu],
                observations=[dict(story(i), answer=said) for _, i, said in graph.checked])


def taught(path):
    """Rules that this experiment taught, as opposed to the background."""
    with World(path) as world:
        records = {r["key"]: r for r in world.project(OWNER, SCOPE)["records"]}
        return {p: list(rs) for p, rs in rules(world, OWNER, SCOPE).items()
                if any("verifier:" + CHECKER_BY in d for k in rs.values() for d in records[k]["payload"].get("depends_on", []))}


def step(what, path, job):
    job = load(job)
    if what == "choose":
        view = state(path, job["public"], job["menu"], 1)
        said = choose(view)
        with World(path) as world:
            payload = dict(schema=QUESTION, state=digest([view["scope"], sorted(map(str, view["table"])), view["observations"]]),
                           candidates=[a for a, _ in job["menu"]], **{k: said[k] for k in ("do", "donor", "why", "scores", "alive", "predicts")})
            world.admit(Key(OWNER, "policy:learn02b", QUESTION, job["episode"], 1), "decision", SCOPE, payload,
                        {"provider": "local-rule", "verifier": "learn02b.policy"}, "proposed")
        return dict(donor=said["donor"], why=said["why"])
    if what == "admit":
        now, want = taught(path), lesson(state(path, job["public"], [], 0))
        for pair, results in now.items():
            if not want or list(pair) != want[:2] or results != [want[2]]:
                part_a.must(app("withdraw", path, rule=list(pair), by=CHECKER_BY))
        if want and now.get(tuple(want[:2])) != [want[2]]:
            behind = [i for _, i, _ in part_a.Graph(path).checked]
            part_a.must(app("teach", path, rule=want, story=behind[-1], by=CHECKER_BY, note="learned from " + " ".join(behind)))
        return dict(lesson=want)
    if what == "ask":
        said = lambda i: (lambda r: [r["status"], r["relation"]])(part_a.must(app("ask", path, scope=job["public"][i]["scope"], question=job["public"][i]["question"], source=i)))
        return {i: said(i) for i in job["targets"]}


def others(path):
    """Everything that is neither a checked answer, a question nor a rule of this experiment: must never change."""
    with World(path) as world:
        out = []
        for scope in (SCOPE, OTHER):
            for r in world.project(OWNER, scope)["records"]:
                if r["payload"].get("schema") not in (part_a.CHECKED, QUESTION) and not (r["kind"] in ("lesson", "observation", "objection") and CHECKER_BY in str(r)):
                    out.append((r["key"], r["state"], r["digest"]))
        return digest(sorted(out))


def rule_run(root, r, q, desk, work):
    from run_b import GOLD_TAG
    work.mkdir(parents=True, exist_ok=True)
    s = q["stories"]
    mine = [*dict.fromkeys(i for k in ("E1", "E2", "A", "B", "D", "A2") for i in s.get(k, []))]
    public = {i: {k: desk.stories[i][k] for k in ("question", "scope")} for i in [*mine, s["elsewhere"], *q["targets"]]}
    base = work / "base.sqlite3"
    if not base.exists():
        part = work / "part.sqlite3"
        part.unlink(missing_ok=True)
        for scope in (SCOPE, OTHER):                        # both projects know the same background rules
            part_a.SCOPE = scope
            there = [dict(id=i, text=desk.stories[i]["text"]) for i in public if public[i]["scope"] == scope]
            keep, part_a.must_app = part_a.app, None
            part_a.app = lambda op, world, **f: keep(op, world, **{"scope": scope, **f})
            part_a.build(part, there, desk.read, [x for x in desk.rules if x[:2] != q["pair"]], "background", ("fixture", "proposed", "reference relations", "fixture/gold", None))
            part_a.app = keep
        part_a.SCOPE = SCOPE
        part.replace(base)
    calls = []

    def run(what, path, **job):
        file = work / "job.json"
        save(file, dict(public=public, **job))
        got = subprocess.run([sys.executable, "-B", str(HERE_B / "journal_b.py"), "--step", what, str(path), str(file)], capture_output=True, text=True)
        if got.returncode:
            raise SystemExit(got.stderr[-1500:])
        calls.append(what)
        return json.loads(got.stdout.splitlines()[-1])
    out, untouched = dict(episodes=[]), others(base)
    before = run("ask", base, targets=q["targets"])
    for n, e in enumerate(desk.panel["episodes"]):
        if e["rule"] != r or e["turn"]:
            continue
        path = work / f"episode{n}.sqlite3"
        shutil.copy(base, path)
        for k, i in enumerate(e["evidence"]):
            deliver(path, i, desk.checker.story(i), k, "given")
        said = run("choose", path, menu=e["menu"], episode=f"e{n}")
        donor = dict(e["menu"]).get(said["donor"])
        row = dict(kind=e["kind"], side=e["side"], why=said["why"], right=donor == e["wants"], checks={})
        if e["kind"] == "reversal":
            again = run("choose", path, menu=e["menu"], episode=f"e{n}")
            row["checks"]["same question after a restart"] = again == said
            deliver(path, donor, desk.checker.story(donor), 9, f"e{n}")
            row["lesson"] = run("admit", path)["lesson"]
            after = run("ask", path, targets=q["targets"])
            row["checks"]["equal to the plain list"] = after == desk.answers(r, row["lesson"]) and before == desk.answers(r, None)
            row["answers"] = after
            with World(path) as world:                      # take back the decisive answer
                world.withdraw(OWNER, "verifier:" + CHECKER_BY, f"verifier:{CHECKER_BY}/{donor}", 1)
            row["checks"]["rule gone after withdrawal"] = run("admit", path)["lesson"] is None and not taught(path)
            clean = work / "clean.sqlite3"
            shutil.copy(base, clean)
            for k, i in enumerate(e["evidence"]):
                deliver(clean, i, desk.checker.story(i), k, "given")
            run("admit", clean)
            row["checks"]["answers equal a clean rebuild"] = run("ask", path, targets=q["targets"]) == run("ask", clean, targets=q["targets"]) == before
            row["checks"]["stale answer refused"] = deliver(path, donor, desk.checker.story(donor), 9, f"e{n}") == "withdrawn" and run("admit", path)["lesson"] is None
            row["checks"]["nothing else changed"] = others(path) == untouched
        out["episodes"].append(row)
    if s.get("A2"):                                         # two independent supports, one is taken back
        path = work / "support.sqlite3"
        shutil.copy(base, path)
        for k, i in enumerate([*s["E1"], *s["A"], *s["A2"]]):
            deliver(path, i, desk.checker.story(i), k, "given")
        first = run("admit", path)["lesson"]
        with World(path) as world:
            world.withdraw(OWNER, "verifier:" + CHECKER_BY, f"verifier:{CHECKER_BY}/{s['A'][0]}", 1)
        out["independent support survives"] = first == q["truth"] == run("admit", path)["lesson"] and taught(path) == {tuple(q["pair"]): [q["truth"][2]]}
    else:
        out["independent support survives"] = "not testable: no second settling story"
    return dict(out, processes=len(calls))


def main():
    if "--step" in sys.argv:
        k = sys.argv.index("--step")
        print(json.dumps(step(*sys.argv[k + 1:k + 4])))
        return 0
    p = argparse.ArgumentParser()
    p.add_argument("--design", action="store_true")
    p.add_argument("--seconds", type=float, default=60)
    a = p.parse_args()
    check(a.design)
    from run_b import Desk
    root, began = folder(a.design), time.time()
    desk = Desk(a.design)
    file = lambda q: root / "journal" / (name(q["pair"]) + ".json")
    todo = [(r, q) for r, q in enumerate(desk.panel["rules"]) if not file(q).exists()]
    with lock("learn02b journal", not a.design):
        for r, q in list(todo):
            if time.time() - began > a.seconds:
                break
            save(file(q), rule_run(root, r, q, desk, root / "worlds" / name(q["pair"])))
            todo.remove((r, q))
            print(name(q["pair"]), round(time.time() - began), "s", flush=True)
    print("left", len(todo))


if __name__ == "__main__":
    sys.exit(main())
