"""Part A on preserved evidence: the stale copy of 01.4, first with the old store code, then with the repaired one. Files are copied, never edited in place.
python -B old15.py old|new"""
from common15 import *
import shutil, subprocess
OLD = Path("<WORK>/brain014/run")
OWNER, SCOPE = "cli-owner", "kinship_text/brain014"
CHECKER = "verifier:donor-family-record"
WORK = BASE / "lifecycle"


def branches():
    out = load(OLD / "outcome.json")
    return [n for n in load(OLD / "jobs.json") if out["admit"][n]["rules"] and not n.endswith("x")]


def registry():
    """Trusted local provenance: story id -> family, written by the panel builder. Not read from any incoming record."""
    return {i["id"]: "family-" + i["id"] for i in load(OLD / "items.json")}


def old():
    """The recorded failure, reproduced with the code it was found in: copy stored, original withdrawn by record, gate run again."""
    sys.path.insert(0, str(OLD))
    import store14 as s
    jobs, rows = load(OLD / "jobs.json"), []
    d = WORK / "old"
    d.mkdir(parents=True, exist_ok=True)
    for n in branches():
        f, j = d / (n + ".sqlite3"), jobs[n]
        shutil.copy(OLD / "world-copy" / (n + ".sqlite3"), f)
        u, a = j["receipts"][-1]
        before = s.admit(f, j)["rules"]
        shutil.copy(f, d / (n + ".live.sqlite3"))                  # the preserved state: rules live, copy not yet delivered
        with s.World(f) as w:
            s.deliver(w, u, a, 9, alias="copy-of-" + u)
        shutil.copy(f, d / (n + ".copied.sqlite3"))                # the preserved failing records: original and renamed copy, both live
        with s.World(f) as w:
            w.withdraw(OWNER, CHECKER, CHECKER + "/" + u, 1)
        rows.append(dict(branch=n, live_before=len(before), live_after=len(s.admit(f, j)["rules"])))
    return rows


def new():
    """The same bytes under the repaired store."""
    from store15 import canonical, World, Key, gate, learned, bind_old, deliver, origins
    jobs, rows, reg = load(OLD / "jobs.json"), [], registry()
    d = WORK / "new"
    d.mkdir(parents=True, exist_ok=True)
    for n in branches():
        j, (u, a) = jobs[n], jobs[n]["receipts"][-1]
        first = jobs[n]["receipts"][0][0]
        row = dict(branch=n)
        def fresh(name, src=".copied.sqlite3"):
            f = d / f"{n}.{name}.sqlite3"
            shutil.copy(WORK / "old" / (n + src), f)
            return f
        f = fresh("base")
        row["source_sha256"] = sha(f)
        with World(f) as w:
            row["unbound_on_opening"] = len(w.evidence(OWNER, SCOPE)["unbound"])
            row["bound"] = bind_old(w, SCOPE, reg)
            row["learned_before_gate"] = len(learned(w, j, SCOPE))
            row["live_before"] = len(gate(w, j, SCOPE)["rules"])
            row["roots_before"] = sorted(origins(w, SCOPE))
        shutil.copy(f, d / f"{n}.bound.sqlite3")
        with World(f) as w:                                      # the exact recorded failure path
            w.withdraw(OWNER, CHECKER, CHECKER + "/" + u, 1)
            row["live_after_withdrawal"] = len(learned(w, j, SCOPE))
            row["live_after_gate"] = len(gate(w, j, SCOPE)["rules"])
            row["late_copy"] = deliver(w, SCOPE, u, a, reg, alias="third-name-" + u)
            row["live_after_late_copy"] = len(gate(w, j, SCOPE)["rules"])
            row["roots_after"], row["unrelated_kept"] = sorted(origins(w, SCOPE)), learned(w, dict(pair=None, unrelated=j["unrelated"]), SCOPE)
        for order in ("copy withdrawn first", "original deleted by name only"):
            g = d / f"{n}.{order.split()[0]}.sqlite3"
            shutil.copy(d / f"{n}.bound.sqlite3", g)
            with World(g) as w:
                if order.startswith("copy"):
                    w.remove_alias(OWNER, CHECKER, CHECKER + "/" + u, 1)      # the original name goes, the renamed copy still shows the source
                    row["live_after_alias_removed"] = len(gate(w, j, SCOPE)["rules"])
                    w.revoke_root(OWNER, SCOPE, reg[u])
                    row["live_after_alias_removed_then_root"] = len(gate(w, j, SCOPE)["rules"])
                else:
                    w.revoke_root(OWNER, SCOPE, reg[first])          # the other source instead
                    row["live_after_the_prior_root_goes"] = len(gate(w, j, SCOPE)["rules"])
        # Clean rebuild: a new file that only ever saw the surviving evidence.
        g = d / f"{n}.clean.sqlite3"
        g.unlink(missing_ok=True)
        with World(g) as c, World(f) as w:
            deliver(c, SCOPE, first, j["receipts"][0][1], reg)
            for r in w.project(OWNER, SCOPE)["records"]:          # the background check and the rule that rests on it
                if r["payload"].get("note") or tuple(r["payload"].get("slot", ())) == tuple(j["unrelated"][:2]):
                    k = Key(*json.loads(r["key"]))
                    how = dict(root="background:" + r["key"]) if r["kind"] == "observation" else dict(clauses=[["background:" + r["payload"]["depends_on"][0]]])
                    c.admit_evidence(k, r["kind"], SCOPE, r["payload"], dict(provider="rebuild"), "supported", **how)
            gate(c, j, SCOPE), gate(w, j, SCOPE)
            keep = lambda p: {k: p[k] for k in ("donor", "answer", "slot", "value", "note") if k in p}      # the claim itself, not its bookkeeping
            shown = lambda x: (origins(x, SCOPE), sorted((r["kind"], r["state"], canonical(keep(r["payload"]))) for r in x.project(OWNER, SCOPE)["records"]))
            row["equals_clean_rebuild"], row["live_records"] = shown(c) == shown(w), len(shown(w)[1])
        rows.append(row)
    return rows


if __name__ == "__main__":
    what = sys.argv[1]
    with ledger("lifecycle on the old branches, " + what):
        r = globals()[what]()
        save(HERE / f"lifecycle-{what}.json", r)
        print(len(r), {k: (sum(x[k] for x in r) if type(r[0][k]) in (int, bool) else r[0][k]) for k in r[0] if k not in ("branch", "source_sha256")})
