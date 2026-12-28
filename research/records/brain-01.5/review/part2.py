from base import *
import sqlite3, shutil, os, glob
t0 = time.perf_counter(); T = Tally()
out, jobs = L(R+"outcome.json"), L(R+"jobs.json"); eps = {e["episode"]: e for e in L(R+"episodes.json")}; M = L(R+"metrics.json")["lifecycle"]
D = "<WORK>/brain015/review/db/"; os.makedirs(D, exist_ok=True)
SC, OT, OW = "kinship_text/brain015", "kinship_text/brain015-other", "cli-owner"
HEAD = """WITH cur AS (SELECT r.*, b.clauses, b.quorum, b.content, b.original FROM records r LEFT JOIN bindings b ON b.key=r.key
 WHERE r.owner=:o AND r.scope=:s AND r.revision > COALESCE((SELECT f.revision FROM floors f WHERE f.owner=r.owner AND f.origin=r.origin AND f.lineage=r.lineage),-1)
 AND NOT EXISTS (SELECT 1 FROM records n WHERE n.owner=r.owner AND n.scope=r.scope AND n.lineage=r.lineage AND n.revision>r.revision)),
 seen AS (SELECT json_extract(clauses,'$[0][0]') root, content FROM cur WHERE kind='observation' AND json_array_length(clauses)=1 AND json_array_length(clauses,'$[0]')=1),
 act AS (SELECT root, MIN(content) c FROM seen WHERE root NOT IN (SELECT root FROM root_floors WHERE owner=:o AND scope=:s) GROUP BY root HAVING COUNT(DISTINCT content)=1)"""
LIVE = HEAD + """ SELECT cur.key, cur.kind, cur.payload, cur.clauses, cur.quorum FROM cur WHERE cur.clauses IS NOT NULL AND EXISTS (SELECT 1 FROM json_each(cur.clauses) c
 WHERE json_array_length(c.value) >= cur.quorum AND NOT EXISTS (SELECT 1 FROM json_each(c.value) x WHERE x.value NOT IN (SELECT root FROM act)))"""
def view(db, s):
    a = dict(o=OW, s=s)
    act = dict(db.execute(HEAD+" SELECT root, c FROM act", a)); rows = db.execute(LIVE, a).fetchall()
    return act, rows, {r for r, in db.execute("SELECT root FROM root_floors WHERE owner=? AND scope=?", (OW, s))}
def opened(src, name):
    shutil.copy(src, D+name); return sqlite3.connect(D+name)
cl = lambda rows: sorted({json.dumps([k, {x: json.loads(p)[x] for x in ("slot","value","note","donor","answer") if x in json.loads(p)}], sort_keys=True) for _, k, p, _, _ in rows if k != "decision"})
nr = Counter(); alt = Counter()
for b, job in jobs.items():
    n = b.split(".")[0]; db = opened(R+"world/"+b+".sqlite3", "w.sqlite3"); act, rows, rev = view(db, SC)
    T.eq("integrity", db.execute("PRAGMA integrity_check").fetchone()[0], "ok", b)
    les = [(json.loads(p), json.loads(c), q) for _, k, p, c, q in rows if k == "lesson"]
    mine = {"+".join(SL[s][0]) for s in eps[n]["pair"]}
    got = {"+".join(p["slot"]): p["value"] for p, _, _ in les if "+".join(p["slot"]) in mine}
    T.eq("final live rules", got, out["gate_replayed"][b]["rules"], b); T.eq("final live rules", got, out["gate_withdrawn"][b]["rules"], b)
    T.eq("active origins", act, out["gate_replayed"][b]["origins"], b); T.eq("active origins", len(act), out["rebuild"][b]["origins"], b)
    T.eq("unrelated rule live", any("+".join(p["slot"]) == "+".join(job["unrelated"][:2]) for p, _, _ in les), True, b)
    for p, c, q in les:
        ok = [x for x in c if len(set(x)) >= max(2, q) and set(x) <= set(act) and not set(x) & rev]
        T.eq("live rule rests on 2+ live unrevoked roots", bool(ok), True, b); nr["live rules"] += 1; alt[len(ok), len(c)] += 1
    # every root of any rule revision is a registered family (or a background source)
    for k, c in db.execute("SELECT r.payload, b.clauses FROM records r JOIN bindings b ON b.key=r.key WHERE r.kind='lesson' AND r.scope=?", (SC,)):
        nr["rule revisions stored"] += 1
        T.eq("rule roots are registered", all(x in set(job["register"].values()) | {"unrelated1","unrelated2"} for y in json.loads(c) for x in y), True, b)
    T.eq("no unbound record in scope", db.execute("SELECT COUNT(*) FROM records r WHERE scope=? AND key NOT IN (SELECT key FROM bindings)", (SC,)).fetchone()[0], 0, b)
    w = job["withdraw"]
    T.eq("revoked roots", rev, {job["register"][w]} if w else set(), b)
    if w:
        root = job["register"][w]
        T.eq("revoked receipts inactive", [k for k, kd, p, c, q in rows if kd == "observation" and any(root in x for x in json.loads(c))], [], b)
        nr["stored receipts of revoked origins"] += sum(1 for c, in db.execute("SELECT b.clauses FROM records r JOIN bindings b ON b.key=r.key WHERE r.scope=? AND r.kind='observation'", (SC,)) if root in c)
        dep = [k for k, c in db.execute("SELECT r.key, b.clauses FROM records r JOIN bindings b ON b.key=r.key WHERE r.scope=? AND r.kind IN ('lesson','decision')", (SC,)) if all(root in x for x in json.loads(c))]
        nr["rules/notes wholly dependent on revoked"] += len(dep)
        T.eq("wholly dependent rules inactive", sorted(set(dep) & {r[0] for r in rows}), [], b)
        ao, ro, vo = view(db, OT); T.eq("other scope keeps origin", root in ao and not vo, True, b)
    ao, ro, _ = view(db, OT); T.eq("other scope rule live", sum(k == "lesson" for _, k, *_ in ro), 1, b)
    # state before the withdrawal: the copied file world-copy was changed by removal and a newcomer, so rules must be gone, receipts kept
    dc = opened(R+"world-copy/"+b+".sqlite3", "c.sqlite3"); ac, rc, _ = view(dc, SC)
    T.eq("copy: learned rules removed, receipts kept", (sum(k == "lesson" for _, k, *_ in rc), len(ac)), (1, len(job["receipts"])+3), b)
    cdb = opened(R+"world/"+b+".clean", "k.sqlite3"); a2, r2, _ = view(cdb, SC)
    T.eq("clean rebuild equal", (a2, cl(r2)), (act, cl(rows)), b)
    for z in (db, dc, cdb): z.close()
W = {b: x for b, x in out["withdraw"].items() if x}
before = {b: len(out["gate"][b]["rules"]) for b in W}
T.eq("lifecycle metrics", (len(W), sum(before.values()), sum(v > 0 for v in before.values())), (M["branches"], M["rules_before"], M["branches_with_a_rule"]))
for b in W: T.eq("lifecycle metrics", W[b]["rules_before"], before[b], b); T.eq("lifecycle metrics", W[b]["rules_after"], len(out["gate_withdrawn"][b]["rules"]), b)
T.eq("lifecycle metrics", sum(x["rules_after"] for x in W.values()), M["rules_after_withdrawal"])
T.eq("lifecycle metrics", {"|".join(k): v for k, v in Counter(tuple(x) for x in out["replay"].values() if x).items()}, M["replies_to_replay"])
T.eq("lifecycle metrics", [sum(x["same"] for x in out["rebuild"].values()), len(out["rebuild"])], M["same_as_clean_rebuild"])
T.eq("lifecycle metrics", sum(sum(x["after"][i] != x["before"][i] for i in x["after"]) > 0 for x in out["ask_withdrawn_before_gate"].values() ), 0+sum(out["ask_withdrawn_before_gate"][b]["after"] != out["ask_withdrawn_before_gate"][b]["before"] for b in out["ask_withdrawn_before_gate"]))
T.eq("lifecycle metrics", (sum(out["record"].values()), sum(x["notes_left"] for x in W.values()), sum(out["stale"].values()), sum(x["other_scope"] != x["before"] for x in out["ask"].values())), (M["notes_written"], M["notes_left"], M["stale_rules_served"], M["other_scope_changes_answers"]))
print("rules before by branch type", Counter((b.split(".")[1][0], v) for b, v in before.items()), "after", Counter((b.split(".")[1][0], x["rules_after"]) for b, x in W.items()))
print("rebuild_with_rules_left", sum(x["rules"] > 0 for x in out["rebuild"].values()), M["rebuild_with_rules_left"], "served before gate", sum(len(x["rules"]) for b, x in out["ask_withdrawn_before_gate"].items() if b in W))
print(dict(nr), "live clauses, all clauses", dict(alt))
o, nw = L(R+"lifecycle-old.json"), {x["branch"]: x for x in L(R+"lifecycle-new.json")}
print("old", len(o), sum(x["live_before"] for x in o), sum(x["live_after"] for x in o))
f = ("learned_before_gate","live_before","live_after_withdrawal","live_after_gate","live_after_late_copy","live_after_alias_removed","live_after_alias_removed_then_root","live_after_the_prior_root_goes","unrelated_kept","equals_clean_rebuild")
print("new", {k: sum(x[k] for x in nw.values()) for k in f}, Counter(x["late_copy"] for x in nw.values()))
print("same branches/live before", all(nw[x["branch"]]["live_before"] == x["live_before"] for x in o), len(nw))
LC = "<WORK>/brain015/lifecycle/"; j14 = L("<WORK>/brain014/run/jobs.json")
for x in o:
    b = x["branch"]; job = j14[b]; tab = {"+".join(SL[s][0]) for s in job["pair"]}
    def learned(db):
        a, r, v = view(db, "kinship_text/brain014"); return {tuple(json.loads(p)["slot"]) for _, k, p, *_ in r if k == "lesson" and "+".join(json.loads(p)["slot"]) in tab}, a, v
    d1 = opened(LC+"new/"+b+".base.sqlite3", "l.sqlite3"); r, a, v = learned(d1); d1.close(); T.eq("old branches by SQL", (len(r), len(v)), (0, 1), b)
    d1 = opened(LC+"new/"+b+".bound.sqlite3", "l.sqlite3"); r, a, v = learned(d1); d1.close(); T.eq("old branches by SQL", (len(r), len(v)), (x["live_before"], 0), b)
    d1 = opened(LC+"new/"+b+".original.sqlite3", "l.sqlite3"); r, a, v = learned(d1); d1.close(); T.eq("old branches by SQL", (len(r), len(v)), (0, 1), b)
    d1 = opened(LC+"old/"+b+".sqlite3", "l.sqlite3")      # old code: no roots; count rules above floors, and distinct donors behind live receipts
    q = d1.execute("SELECT r.payload FROM records r WHERE r.kind='lesson' AND r.state='supported' AND r.revision > COALESCE((SELECT f.revision FROM floors f WHERE f.owner=r.owner AND f.origin=r.origin AND f.lineage=r.lineage),-1) AND NOT EXISTS (SELECT 1 FROM records n WHERE n.lineage=r.lineage AND n.revision>r.revision)").fetchall(); d1.close()
    T.eq("old code still serves the rule", len({tuple(json.loads(p)["slot"]) for p, in q if "slot" in json.loads(p) and "+".join(json.loads(p)["slot"]) in tab}), x["live_after"], b)
T.show()
B = "<WORK>/brain015/"; F = L(R+"FROZEN.json"); sh = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
print("frozen files", len(F["files"]), "changed", [n for n, d in F["files"].items() if sh(B+n) != d], "earlier changed", sum(sh(n) != d for n, d in F["earlier"].items()), {k: v for k, v in F.items() if k in ("panel_exists", "store_clean")})
o = sorted((os.stat(B+p).st_mtime, p) for p in ["PLAN-15.md","run/FROZEN.json","run/items.json","sealed/checker.json","sealed/gold.json","run/panel.jsonl","run/plans.json","run/guards.json","run/jobs.json","run/replies.json","run/states.json","run/asks.json","run/outcome.json","run/decisions.json","run/scores.json","run/scores.jsonl","run/metrics.json","run/natural/items.json","sealed/natural/gold.json","run/natural/panel.jsonl","run/challenge/cases.json","sealed/challenge/hidden.json","run/clashes.json","run/clash-metrics.json","run/clash-detail.json"])
print([(p.split("/",1)[-1], round(t-o[0][0], 2)) for t, p in o])
led = [json.loads(l) for l in open(R+"LEDGER.jsonl")]; print("ledger", sum(x["seconds"] for x in led), len(led))
print("sec", round(time.perf_counter()-t0, 1))
