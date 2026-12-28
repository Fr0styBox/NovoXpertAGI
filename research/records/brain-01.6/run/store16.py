"""Receipts and learned rules on the repaired store. The origin of a receipt comes from a local register, never from the record.
As a program: python -B store16.py STEP FOLDER [DATABASES], called by run15.py, one process per step."""
from common16 import *
from itertools import combinations
sys.path.insert(0, "<WORK>/brain015/store")
from core.orchestration.world import Key, World, canonical

OWNER, SCOPE, OTHER = "cli-owner", "kinship_text/brain015", "kinship_text/brain015-other"
RECEIPT, RULE = "novoxpert.brain014-receipt/1", "novoxpert.typed-rule/1"
CHECKER = "verifier:donor-family-record"
BY = {"provider": "local-verifier", "verifier": "donor-family-record"}


class Teacher:
    """The disconnected teacher. Any attempt is counted and fails."""
    attempts = 0

    def __getattr__(self, name):
        Teacher.attempts += 1
        raise RuntimeError("The teacher is disconnected")


def said(answer):
    return {"answer": answer}                                     # the normalized evidence of one donor question


def deliver(w, scope, uid, answer, register, alias=None):
    """One checked receipt. Unknown stories have no origin and are quarantined."""
    root = register.get(uid)
    return w.admit_evidence(Key(OWNER, CHECKER, RECEIPT, alias or uid, 1), "observation", scope, dict(donor=uid, answer=answer), BY, "supported",
                            **(dict(root=root, content=said(answer)) if root else {})).outcome


def origins(w, scope):
    return w.evidence(OWNER, scope)["active"]


def observations(w, scope):
    """{root: (donor, answer)}: one vote per live origin, whatever the number of records."""
    live = set(origins(w, scope))
    bound = {k: json.loads(c) for k, c in w._db.execute("SELECT key, clauses FROM bindings")} if w.rooted else {}
    out = {}
    for r in w.project(OWNER, scope)["records"]:
        if r["kind"] == "observation" and r["state"] == "supported" and "donor" in r["payload"] and r["key"] in bound:
            root = bound[r["key"]][0][0]
            if root in live:
                out[root] = r["payload"]["donor"], r["payload"]["answer"]
    return dict(sorted(out.items()))


def rules_of(w, scope):
    return {tuple(r["payload"]["slot"]): r for r in w.project(OWNER, scope)["records"] if r["kind"] == "lesson" and r["state"] == "supported" and "slot" in r["payload"]}


def learned(w, job, scope):
    """{slot index: value} of the live rules of this pair; without a pair: is the unrelated rule live?"""
    rules = rules_of(w, scope)
    if job["pair"] is None:
        return tuple(job["unrelated"][:2]) in rules
    return {j: rules[tuple(SLOTS[s][0])]["payload"]["value"] for j, s in enumerate(job["pair"]) if tuple(SLOTS[s][0]) in rules}


def teach(w, scope, slot, value, clauses, basis):
    lineage = scope + "/" + "+".join(slot)
    k = Key(OWNER, "rules", RULE, lineage, w.latest(OWNER, "rules", "rules/" + lineage) + 1)
    return w.admit_evidence(k, "lesson", scope, dict(slot=list(slot), value=value, basis=basis), {"provider": "local-rule", "verifier": "two-source gate"}, "supported", clauses=clauses, quorum=2).outcome


def decide(job, obs):
    """The two-source gate on live origins: {slot index: (value, minimal sets of origins that admit it alone)}."""
    donors = {root: Donor(u, root, tuple(Forecast(a, frozenset(s)) for a, s in job["forecasts"][u])) for root, (u, _) in obs.items() if u in job["forecasts"]}
    B = Bridge(job["domains"], list(donors.values()) or [Donor("-", "-", (Forecast(None, frozenset()),) * len(list(product(*job["domains"]))))])
    state = lambda roots: B.state([obs[r] for r in roots])
    full, out = state(sorted(donors)), {}
    for j, v in full["rules"].items():
        sets = []
        for n in range(2, len(donors) + 1):
            for c in combinations(sorted(donors), n):
                if not any(set(s) <= set(c) for s in sets) and state(c)["rules"].get(j) == v:
                    sets.append(c)
        out[j] = v, [list(c) for c in sets]
    return out, full


def gate(w, job, scope):
    """Recompute from live origins only; write what changed. Rules without support are gone already, a changed basis is a new revision."""
    obs = observations(w, scope)
    want, full = decide(job, obs)
    basis, now = digest(origins(w, scope)), rules_of(w, scope)
    for j, s in enumerate(job["pair"]):
        slot = tuple(SLOTS[s][0])
        r = now.get(slot)
        if j not in want:
            if r:
                w.withdraw(OWNER, "rules", "rules/" + scope + "/" + "+".join(slot), r["revision"])
        elif r is None or r["payload"]["value"] != want[j][0] or r["payload"].get("basis") != basis:
            teach(w, scope, slot, want[j][0], want[j][1], basis)
    return dict(rules=learned(w, job, scope), sets={j: v[1] for j, v in want.items()}, conflict=full["conflict"], receipts=len(obs), alive=list(full["alive"]))


def bind_old(w, scope, register):
    """Give the records of 01.4 their origins from the register. Rows are added, no old row is changed."""
    n = dict(receipts=0, rules=0, other=0, unresolved=0)
    rows = [r for r in w.history(OWNER) if r["scope"] == scope]
    key = lambda r: Key(OWNER, r["origin"], r["source_schema"], r["lineage"][len(r["origin"]) + 1:], r["revision"])
    for r in rows:
        if r["kind"] != "observation":
            continue
        u = r["payload"].get("donor")
        if u is None:                                             # the background check of the unrelated rule
            n["other"] += w.bind(key(r), root="background:" + r["key"]) == "bound"
        elif u in register:
            n["receipts"] += w.bind(key(r), root=register[u], content=said(r["payload"]["answer"])) == "bound"
        else:
            n["unresolved"] += 1
    roots = {k: json.loads(c)[0][0] for k, c in w._db.execute("SELECT key, clauses FROM bindings")}
    for r in rows:
        if r["kind"] == "lesson":
            clause = sorted({roots[k] for k in r["payload"]["depends_on"]})
            n["rules"] += w.bind(key(r), clauses=[clause], quorum=len(clause)) == "bound"
    return n


# Steps of the panel run ------------------------------------------------------
def background(w, scope, name, slot, value):
    """A rule with two sources of its own."""
    for i in "12":
        w.admit_evidence(Key(OWNER, "verifier:" + name, RECEIPT, name + i, 1), "observation", scope, dict(note=name + i), BY, "supported", root=name + i)
    return teach(w, scope, tuple(slot), value, [[name + "1", name + "2"]], None)


def start(path, job):
    path.unlink(missing_ok=True)
    with World(path) as w:
        background(w, SCOPE, "unrelated", job["unrelated"][:2], job["unrelated"][2])
        got = [deliver(w, SCOPE, u, a, job["register"]) for u, a in job["receipts"]]
        # The same origins are live in the other scope too, under a rule with another value.
        for u, a in job["receipts"]:
            deliver(w, OTHER, u, a, job["register"], alias="other-" + u)
        background(w, OTHER, "foreign", job["foreign"][:2], job["foreign"][2])
        return got


def regate(path, job):
    with World(path) as w:
        g = gate(w, job, SCOPE)
        return dict(rules={"+".join(SLOTS[job["pair"][j]][0]): v for j, v in g["rules"].items()}, sets=g["sets"], conflict=g["conflict"], alive=g["alive"], origins=origins(w, SCOPE), other_origins=sorted(origins(w, OTHER)),
                    unrelated=tuple(job["unrelated"][:2]) in rules_of(w, SCOPE), foreign=tuple(job["foreign"][:2]) in rules_of(w, OTHER), records=w.counts()["records"], generation=w.generation, file_schema=w._db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()[0])


CACHE = {}


def ask(path, job):
    """The target process: partial table, the scope's live rules, links and question. A learned rule whose evidence moved since the gate is not served."""
    teacher = Teacher()
    with World(path) as w:
        here, there, basis = rules_of(w, SCOPE), rules_of(w, OTHER), digest(origins(w, SCOPE))
    mine, where, episode = [tuple(SLOTS[s][0]) for s in job["pair"]], {s[0]: n for n, s in enumerate(SLOTS)}, path.name.split(".")[0]
    fresh = {s: r for s, r in here.items() if s not in mine or r["payload"]["basis"] == basis}
    base = {tuple(k.split("+")): v for k, v in job["partial"].items()}

    def answers(rules, but=()):
        t = dict(base)
        for s, r in rules.items():
            if s not in but:
                t.update(fill(where[s], r["payload"]["value"]))
        k = episode, tuple(sorted(t.items()))
        if k not in CACHE:
            CACHE[k] = {i: {f: z[f] for f in ("answer", "status")} for i, x in job["targets"].items() for z in [solve([tuple(e) for e in x["edges"]], x["query"], t)]}
        return CACHE[k]
    return dict(before=answers(fresh, mine), after=answers(fresh), other_scope=answers(there), without={j: answers(fresh, [m]) for j, m in enumerate(mine)}, rules=sorted("+".join(s) for s in fresh if s in mine), stale=len(here) - len(fresh), teacher_attempts=teacher.__class__.attempts)


def remove(path, job):
    """On a copy: take back the learned rules only, keep every receipt."""
    with World(path) as w:
        return sum(len(w.withdraw(OWNER, "rules", "rules/" + SCOPE + "/" + "+".join(s), r["revision"])) for s, r in rules_of(w, SCOPE).items() if s in {tuple(SLOTS[x][0]) for x in job["pair"]})


def record(path, job):
    """Keep both hypotheses of a changed answer. The note rests on the learned rules and falls with them."""
    asks = load(path.parent.parent / "asks.json")[path.name.split(".")[0]]
    a, n = ask(path, asks), 0
    with World(path) as w:
        rules = [r["key"] for s, r in rules_of(w, SCOPE).items() if s in {tuple(SLOTS[x][0]) for x in job["pair"]}]
        for i, x in a["before"].items():
            y = a["after"][i]
            if x["answer"] and x != y:
                n += w.admit_evidence(Key(OWNER, "decisions", "novoxpert.rival/1", i, 1), "decision", SCOPE, dict(case=i, before=x, after=y, verified=None), dict(provider="local"), "disputed", upstream=rules).outcome == "imported"
    return n


def stale(path, job):
    """New evidence arrives and nobody runs the gate."""
    with World(path) as w:
        w.admit_evidence(Key(OWNER, CHECKER, RECEIPT, "newcomer", 1), "observation", SCOPE, dict(note="newcomer"), BY, "supported", root="newcomer")
        basis, mine = digest(origins(w, SCOPE)), {tuple(SLOTS[x][0]) for x in job["pair"]}
        return sum(r["payload"]["basis"] == basis for s, r in rules_of(w, SCOPE).items() if s in mine)


def withdraw(path, job):
    if not job["withdraw"]:
        return None
    with World(path) as w:
        u = job["withdraw"]
        a = dict(job["receipts"])[u]
        copies = [deliver(w, SCOPE, u, a, job["register"], alias="copy-of-" + u),
                  w.admit_evidence(Key(OWNER, "importer", RECEIPT, "retold-" + u, 1), "observation", SCOPE, dict(donor=u, answer=a, retold=True), dict(provider="importer"), "supported", upstream=[Key(OWNER, CHECKER, RECEIPT, "copy-of-" + u, 1)]).outcome]
        before = learned(w, job, SCOPE)
        w.withdraw(OWNER, CHECKER, CHECKER + "/" + u, 1)
        return dict(copies=copies, rules_before=len(before), rules_after=len(learned(w, job, SCOPE)), notes_left=sum(r["kind"] == "decision" for r in w.project(OWNER, SCOPE)["records"]), other_rule_kept=tuple(job["foreign"][:2]) in rules_of(w, OTHER), same_origin_live_in_other_scope=job["register"][u] in origins(w, OTHER))


def replay(path, job):
    """A new process delivers the withdrawn receipt again: same name, new name, and with a conflicting answer."""
    if not job["withdraw"]:
        return None
    u, a = job["withdraw"], dict(job["receipts"])[job["withdraw"]]
    with World(path) as w:
        return [deliver(w, SCOPE, u, a, job["register"]), deliver(w, SCOPE, u, a, job["register"], alias="new-name-" + u), deliver(w, SCOPE, u, "other", job["register"], alias="changed-" + u), deliver(w, SCOPE, "unknown-story", a, job["register"])]


def rebuild(path, job):
    """A new file that only ever sees the surviving receipts, in reverse order, must end with the same claims and origins."""
    g = path.with_name(path.name.replace(".sqlite3", ".clean"))
    g.unlink(missing_ok=True)
    keep = lambda p: {k: p[k] for k in ("slot", "value", "note", "donor", "answer") if k in p}
    def shown(w):
        return origins(w, SCOPE), sorted({canonical([r["kind"], r["state"], keep(r["payload"])]) for r in w.project(OWNER, SCOPE)["records"] if r["kind"] != "decision"})
    with World(g) as c, World(path) as w:
        for u, a in reversed(job["receipts"]):
            if u != job["withdraw"]:
                deliver(c, SCOPE, u, a, job["register"])
        gate(c, job, SCOPE)
        background(c, SCOPE, "unrelated", job["unrelated"][:2], job["unrelated"][2])
        gate(c, job, SCOPE)
        return dict(same=shown(c) == shown(w), rules=len(learned(w, job, SCOPE)), origins=len(origins(w, SCOPE)))


if __name__ == "__main__":
    step, folder = sys.argv[1], Path(sys.argv[2])
    base = Path(sys.argv[3]) if len(sys.argv) > 3 else folder / "world"
    jobs = load(folder / ("asks.json" if step == "ask" else "jobs.json"))      # the target process never opens receipts or forecasts
    out = {}
    for n, j in jobs.items():
        if step == "ask":
            for f in sorted(base.glob(n + ".*.sqlite3")):
                out[f.name[:-8]] = ask(f, j)
        else:
            out[n] = globals()[step](base / (n + ".sqlite3"), j)
    print(json.dumps(out))
