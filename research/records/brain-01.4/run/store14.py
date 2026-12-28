"""Durable branches on the application's World store. Every step is its own process. Called by run14.py: python -B store14.py STEP FOLDER [DATABASES]."""
from common14 import *
sys.path.insert(0, "<WORK>/brain01/app")
from core.orchestration.world import Key, World

OWNER, SCOPE, OTHER = "cli-owner", "kinship_text/brain014", "kinship_text/brain014-other"
RECEIPT, RULE = "novoxpert.brain014-receipt/1", "novoxpert.typed-rule/1"
CHECKER = "verifier:donor-family-record"


class Teacher:
    """The disconnected teacher. Any attempt is counted and fails."""
    attempts = 0

    def __getattr__(self, name):
        Teacher.attempts += 1
        raise RuntimeError("The teacher is disconnected")


def live(world, scope=SCOPE):
    rec = world.project(OWNER, scope)["records"]
    got = [r for r in rec if r["kind"] == "observation" and "donor" in r["payload"]]
    rules = {tuple(r["payload"]["slot"]): r for r in rec if r["kind"] == "lesson" and r["state"] == "supported" and "slot" in r["payload"]}
    return sorted(got, key=lambda r: r["payload"]["order"]), rules


def deliver(world, uid, reply, order, alias=None):
    k = Key(OWNER, CHECKER, RECEIPT, alias or uid, 1)
    return world.admit(k, "observation", SCOPE, dict(donor=uid, root="family-" + uid, answer=reply, order=order), {"provider": "local-verifier", "verifier": "donor-family-record"}, "supported").outcome


def teach(world, slot, value, by, scope=SCOPE):
    lineage = scope + "/" + "+".join(slot)
    k = Key(OWNER, "rules", RULE, lineage, world.latest(OWNER, "rules", "rules/" + lineage) + 1)
    world.admit(k, "lesson", scope, dict(slot=list(slot), value=value, depends_on=by), {"provider": "local-rule", "verifier": "brain014.gate"}, "proposed")
    world.promote(k, Key(*key_of(world, by[0])))


def key_of(world, text):
    r = next(r for r in world.history(OWNER) if r["key"] == text)
    return OWNER, r["origin"], r["source_schema"], r["lineage"][len(r["origin"]) + 1:], r["revision"]


def start(path, job):
    path.unlink(missing_ok=True)
    with World(path) as w:                                        # one unrelated, supported rule with a source of its own
        seen = Key(OWNER, "verifier:background", RECEIPT, "background", 1)
        w.admit(seen, "observation", SCOPE, dict(note="background check"), {"provider": "local-verifier", "verifier": "background"}, "supported")
        teach(w, job["unrelated"][:2], job["unrelated"][2], [seen.text])
        return [deliver(w, u, a, n) for n, (u, a) in enumerate(job["receipts"])]


def admit(path, job):
    """Recompute from live receipts only. Teach what the gate accepts, take back what it no longer accepts."""
    d = [Donor(u, "family-" + u, tuple(Forecast(a, frozenset(s)) for a, s in f)) for u, f in job["forecasts"].items()]
    with World(path) as w:
        got, rules = live(w)
        obs, roots, refused, keys = [], set(), 0, {}
        for r in got:
            p = r["payload"]
            if p["root"] in roots:
                refused += 1                                      # a second record of the same family is no second source
                continue
            roots.add(p["root"])
            obs.append((p["donor"], p["answer"]))
            keys[p["root"]] = r["key"]
        st = Bridge(job["domains"], d).state(obs)
        want = {tuple(SLOTS[job["pair"][j]][0]): (v, [keys[x] for x in st["support"][j]]) for j, v in st["rules"].items()}
        mine = {tuple(SLOTS[s][0]) for s in job["pair"]}
        for slot, r in rules.items():
            if slot in mine and (slot not in want or want[slot][0] != r["payload"]["value"] or sorted(want[slot][1]) != sorted(r["payload"]["depends_on"])):
                w.withdraw(OWNER, "rules", "rules/" + SCOPE + "/" + "+".join(slot), r["revision"])
        left = live(w)[1]
        for slot, (value, by) in want.items():
            if slot not in left:
                teach(w, slot, value, by)
        rules = live(w)[1]
        return dict(rules={"+".join(s): r["payload"]["value"] for s, r in rules.items() if s in mine}, conflict=st["conflict"], refused_duplicates=refused, receipts=len(got),
                    unrelated=tuple(job["unrelated"][:2]) in rules, live=digest([[r["payload"] for r in live(w)[0]], sorted([s, r["payload"]["value"], r["payload"]["depends_on"]] for s, r in rules.items())]))


CACHE = {}


def ask(path, job):
    """The target process: partial table, the scope's rules, links and question. Each target alone, no memory between targets."""
    teacher = Teacher()
    with World(path) as w:
        here, there = live(w)[1], live(w, OTHER)[1]
    base = {tuple(k.split("+")): v for k, v in job["partial"].items()}
    where, episode = {s[0]: n for n, s in enumerate(SLOTS)}, path.name.split(".")[0]

    def said(rules, but=()):
        t = dict(base)
        for s, r in rules.items():
            if s not in but:
                t.update(fill(where[s], r["payload"]["value"]))
        k = episode, tuple(sorted(t.items()))                     # the same table and target give the same answer: solved once per process
        if k not in CACHE:
            CACHE[k] = {i: solve([tuple(e) for e in x["edges"]], x["query"], t)["answer"] for i, x in job["targets"].items()}
        return CACHE[k]
    mine = [tuple(SLOTS[s][0]) for s in job["pair"]]
    return dict(after=said(here), wrong_scope=said(there), without={j: said(here, [m]) for j, m in enumerate(mine)}, rules=sorted("+".join(s) for s in here if s in mine), teacher_attempts=Teacher.attempts)


def remove(path, job):
    """On a copy: take back the learned rules only, keep every receipt."""
    with World(path) as w:
        mine, n = {tuple(SLOTS[s][0]) for s in job["pair"]}, 0
        for slot, r in live(w)[1].items():
            if slot in mine:
                n += len(w.withdraw(OWNER, "rules", "rules/" + SCOPE + "/" + "+".join(slot), r["revision"]))
        return n


def withdraw(path, job):
    with World(path) as w:
        return len(w.withdraw(OWNER, CHECKER, CHECKER + "/" + job["receipts"][-1][0], 1)) if len(job["receipts"]) > 1 else 0


def replay(path, job):
    with World(path) as w:
        return deliver(w, *job["receipts"][-1], len(job["receipts"]) - 1) if len(job["receipts"]) > 1 else None


def duplicate(path, job):
    """The same family once more under another record name."""
    with World(path) as w:
        return deliver(w, *job["receipts"][0], 9, alias="copy-of-" + job["receipts"][0][0])


if __name__ == "__main__":
    step, folder = sys.argv[1], Path(sys.argv[2])
    base = Path(sys.argv[3]) if len(sys.argv) > 3 else folder / "world"
    jobs = load(folder / ("asks.json" if step == "ask" else "jobs.json"))          # the target process never opens receipts or forecasts
    out = {}
    for n, j in jobs.items():
        if step == "ask":
            for f in sorted(base.glob(n + ".*.sqlite3")):
                out[f.name[:-8]] = ask(f, j)
        else:
            out[n] = globals()[step](base / (n + ".sqlite3"), j)
    print(json.dumps(out))
