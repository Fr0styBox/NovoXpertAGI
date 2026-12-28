"""Store steps, one process per step. python -B store18.py STEP FOLDER [WORLDS]   Unchanged steps of 01.7; the asking step is ask18.py."""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "kit"), "<WORK>/brain017/kit", "<WORK>/brain016/kit", "<WORK>/brain014/kit4", "<WORK>/brain012/kit"]
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
from disputes import *
STORE = "<WORK>/brain015/store"
SCOPE, OTHER = "kinship_text/brain018", "kinship_text/brain018-other"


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
    jobs = load(folder / "jobs.json")
    print(json.dumps({n: globals()[step](base / (n + ".sqlite3"), j) for n, j in jobs.items()}))
