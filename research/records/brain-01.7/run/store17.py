"""Store steps, one process per step. python -B store17.py STEP FOLDER [WORLDS]   The process of step `ask` gets links, questions, the partial table and the databases; no label, no forecast."""
from common17 import *
from disputes import *
STORE = "<WORK>/brain015/store"
SCOPE, OTHER = "kinship_text/brain017", "kinship_text/brain017-other"


class Teacher:
    """Disconnected. Any use is counted and raises."""
    attempts = 0

    def __getattr__(self, name):
        Teacher.attempts += 1
        raise RuntimeError("The teacher is disconnected")


def learn(path, job):
    path.unlink(missing_ok=True)
    with open_world(path, STORE) as w:
        for q, a in job["receipts"]:
            deliver(w, SCOPE, job, q, "TERM", a, "receipt")
            deliver(w, OTHER, job, q, "TERM", a, "receipt", alias="other-" + q)
        gate_pass(w, OTHER, job)
        return gate_pass(w, SCOPE, job)


def challenge(path, job):
    with open_world(path, STORE) as w:
        got = [deliver(w, SCOPE, job, q, m, v, "challenge") for q, m, v in job["challenges"]]
        unchanged = served(w, SCOPE, job, True)                 # evidence moved, no gate pass yet
        return dict(delivered=got, before_gate=unchanged, after=gate_pass(w, SCOPE, job))


def regate(path, job):
    with open_world(path, STORE) as w:
        n = w.counts()["records"]
        return dict(state=gate_pass(w, SCOPE, job), other=state(w, OTHER, job), written=w.counts()["records"] - n)


def ask(path, job):
    teacher = Teacher()
    with open_world(path, STORE) as w:
        s, other = served(w, SCOPE, job, job["replace"]), served(w, OTHER, job, True)
    base = {tuple(k.split("+")): v for k, v in job["partial"].items()}
    out = {}
    def answers(rules):
        k = tuple(sorted(rules.items()))
        if k not in out:
            t = L.table(job["pair"], rules, base)
            out[k] = {u: L.solve([tuple(e) for e in x["edges"]], x["query"], t)["answer"] for u, x in job["cases"].items()}
        return out[k]
    a, branches = answers(s["experimental"]), [answers(b) for b in s["committed_branches"]]
    return dict(rules=s["experimental"], stale=s["stale"], experimental=a, committed={u: settle([b[u] for b in branches]) for u in a}, other_rules=other["experimental"], teacher_attempts=teacher.__class__.attempts)


def withdraw(path, job):
    """The last fresh source is withdrawn; a late copy under a new name, the old record again and a retelling follow."""
    if len(job["challenges"]) < 2:
        return None
    q, m, v = job["challenges"][-1]
    with open_world(path, STORE) as w:
        w.withdraw(OWNER, CHECKER, CHECKER + "/" + q, 1)
        first = gate_pass(w, SCOPE, job)
        late = [deliver(w, SCOPE, job, q, m, v, "challenge"), deliver(w, SCOPE, job, q, m, v, "challenge", alias="late-copy-" + q)]
        return dict(first=first, late=late, after=gate_pass(w, SCOPE, job))


def rebuild(path, job):
    """A new file that receives the same live evidence in the opposite order must end in the same view."""
    g = path.with_name(path.name.replace(".sqlite3", ".again"))
    g.unlink(missing_ok=True)
    with open_world(g, STORE) as c, open_world(path, STORE) as w:
        for q, m, v in reversed(job["challenges"]):
            deliver(c, SCOPE, job, q, m, v, "challenge")
        for q, a in reversed(job["receipts"]):
            deliver(c, SCOPE, job, q, "TERM", a, "receipt")
        gate_pass(c, SCOPE, job)
        return dict(same=state(c, SCOPE, job) == state(w, SCOPE, job))


if __name__ == "__main__":
    step, folder = sys.argv[1], Path(sys.argv[2])
    base = folder / (sys.argv[3] if len(sys.argv) > 3 else "world")
    jobs = load(folder / ("asks.json" if step == "ask" else "jobs.json"))
    if step == "ask":
        cases = load(folder / "cases.json")
        jobs = {n: dict(j, cases=cases[j["episode"]]) for n, j in jobs.items()}
    print(json.dumps({n: globals()[step](base / (n + ".sqlite3"), j) for n, j in jobs.items()}))
