"""The five tests of Brain 01.1 (PLAN-11). Each step runs once, in this order:

  freeze | t1 | donors | calibrate | t3 | t4 a, b, c | t5

Labels are opened only after the readings of a step were locked by digest. Prints counts, never story text.
"""
import subprocess, shutil, math
from dataclasses import asdict
import fg
from common import *

APP, HOME, OLD = ROOT / "app", ROOT / "home", Path("<WORK>/opt06/ergt-home-v3")
OUT, KIT = RUN / "e", ROOT / "kit11"
PY = "<PYTHON>"
OWNER, REAL, SCRATCH = "cli-owner", "kinship_text/brain01.1-v1", "kinship_text/brain01.1-scratch"
WORLD, BY = OUT / "world.sqlite3", "family-record"
sys.path.insert(0, str(APP))
FILES = ["PLAN-11.md", "run/common.py", "run/fg.py", "run/run_e.py", "run/prepare_e.py", "run/select_key.py", "run/signature.json", "run/e-items.json",
         "home/config.json", "home/ergt_reader.py", *(f"sealed/e-labels-{r}.json" for r in ("donor", "calibration", "sealed", "fault")),
         "kit11/src/guarded_geometry.py", "kit11/src/panel_report.py", "kit11/src/paired_score.py", "kit11/parent/reference/geometry_contract.py"]
ORDER = {"s1": "CDE", "s2": "DEC", "s3": "ECD", "s4": "CDE", "s5": "DEC", "s6": "ECD"}


def key(scope=REAL):
    return {"scope": scope, "pattern": load(RUN / "signature.json")["pattern"], "world": 0, "direction": "anchor_to_mention"}


def app_commit():
    git = lambda *a: subprocess.run(["git", "--no-optional-locks", "-C", str(APP), *a], capture_output=True, text=True).stdout.strip()
    if git("status", "--porcelain"):
        raise SystemExit("The application checkout is not clean")
    return git("rev-parse", "HEAD")


def revision():
    f = load(RUN / "FROZEN-E.json")
    changed = [x for x, d in f["files"].items() if sha(where(x)) != d]
    if changed or app_commit() != f["app"] or fg.commit() != f["engine"]:
        raise SystemExit(f"Changed since the freeze: {changed or 'a commit'}")
    return digest(f)


def items(role):
    return [i for i in load(RUN / "e-items.json") if i["role"] == role]


def labels(role):
    return load(SEALED / f"e-labels-{role}.json")


def once(name):
    if (OUT / name).exists():
        raise SystemExit("Already done: " + name)
    OUT.mkdir(exist_ok=True)


def cli(op, *args, home=HOME, ok=(0,)):
    env = {**os.environ, "NOVOX_ERGT_HOME": str(home), "NOVOX_ERGT_PYTHON": PY, "PYTHONUTF8": "1"}
    p = subprocess.run([PY, "-B", str(APP / "applications/cli/v3.py"), op, *map(str, args)], capture_output=True, text=True, encoding="utf-8", env=env, timeout=100)
    if p.returncode not in ok:
        raise SystemExit(f"{op} exited {p.returncode}: {p.stderr[-400:]}")
    return json.loads(p.stdout)


def cli_read(item, mode, world, scope=REAL, home=HOME, extra=()):
    text = OUT / "text.tmp"
    text.write_text(item["text"], encoding="utf-8")
    try:
        more = [] if mode == "off" else ["--experience", mode, "--episode", item["id"], "--role", item["role"], "--group", item["family"], "--chain", item["chain"],
                                        "--pattern", key()["pattern"], "--field-world", 0]
        return cli("read", "kinship_text", "--text-file", text, *(x for n, g in item["genders"].items() for x in ("--gender", f"{n}={g}")),
                   "--question", *item["question"], "--source", item["id"], "--scope", scope, "--world", world, "--timeout", 90, *more, *extra, home=home)
    finally:
        text.unlink()


class Lab:
    """The engine in one warm process and the application's own functions."""
    def __init__(self):
        self.torch, self.X, self.K, self.reader = fg.engine()
        from core.orchestration import guard
        from core.orchestration.reader import Region, check_response
        from core.orchestration.world import World
        from adapters.readers.world_bridge import store_reading
        self.guard, self.World, self.Region, self.check_response, self.store = guard, World, Region, check_response, store_reading
        c = load(HOME / "config.json")
        self.version = f"ergt-nt3/{c['commit'][:12]}/{c['checkpoints']['kinship_text']['sha256'][:12]}"
        self.fingerprint = "sha256:" + c["checkpoints"]["kinship_text"]["sha256"]

    def capture(self, i):
        return self.X.capture(self.reader, i["text"], i["genders"], i["question"], i["id"])

    def observe(self, cap, k):
        return self.X.replay(self.reader, cap, {"contract": self.X.CONTRACT, "mode": "observe", "scope": k["scope"], "key": k})

    def run(self, cap, request, **more):
        record, trace = self.X.replay(self.reader, cap, request, **more)
        if trace["status"] == "rejected":
            raise SystemExit("Control failure: " + trace["reason"])
        return record, trace

    def region(self, i, source=None):
        return self.Region(source or i["id"], i["text"], "kinship_text")

    def admit(self, w, k, i, trace=None, record=None, name=None, group=None, role="donor", source=None, chain=None, parent=None):
        """An episode and its observed reading through the ordinary admission path."""
        name, where = name or i["id"], self.region(i, source or name)
        out = self.guard.admit_episode(w, OWNER, k["scope"], name, role, region=where, group=group or i["family"], chain=chain or i["chain"], reader=self.version, derived_from=parent)
        if trace is None or not out["ok"]:
            return out
        rows = [{"head": e["source"], "tail": e["target"], "relation": e["relation"], "span": [0, len(i["text"])]} for e in record["events"]]
        answer = {"schema": "novoxpert.reader.response/1", "status": "proposed", "reason": "ergt_prediction",
                  "reader": {"family": "ergt-nt3", "version": self.version, "fingerprint": self.fingerprint, "tasks": ["kinship_text"], "geometry": trace},
                  "reading": {"source": where.source, "bindings": rows, "alternatives": [], "unresolved": []}}
        result = self.check_response(json.loads(json.dumps(answer)), where, provider="ergt")
        if not result.usable:
            raise SystemExit("The application refused a trace: " + result.reason)
        self.store(w, OWNER, k["scope"], where, result, episode=name)
        return out

    def check(self, w, k, name, group, relations, links, by=BY):
        rec = {"schema": self.guard.FAMILY_RECORD, "episode": name, "group": group, "links": links, "complete": True}
        return [self.guard.check_binding(w, OWNER, k["scope"], name, r, rec, by) for r in relations]


def links(record_or_edges, names):
    rows = [(e["source"], e["relation"], e["target"]) for e in record_or_edges["events"]] if type(record_or_edges) is dict else record_or_edges
    return sorted(f"p{names.index(a)}|{r}|p{names.index(b)}" for a, r, b in rows)


def said(record):
    return record["decision"]["answer"] if record["decision"]["status"] == "answered" else None


def view(record, trace, names):
    return dict(links=links(record, names), answer=said(record), status=record["decision"]["status"], cells=trace["cells"], changed=trace["cells_changed"],
                projected=trace["cells_projected"], first=trace["first_difference"], shift=trace["max_pointer_shift"], u=trace["u"], q=trace["q"], raw=trace["raw_sha256"],
                bindings=[[b["source"], b["relation"], b["target"], b["anchor"], b["source_mention"], b["target_mention"], *(round(m, 3) for m in b["margin"])] for b in trace["bindings"]])


def harm(before, after, gold, target):
    """Differences of one reading against the unassisted one, scored with the sealed relations."""
    b, a, g = set(before["links"]), set(after["links"]), set(gold)
    st = lambda x: "abstained" if x is None else "correct" if x == target else "wrong"
    s, t = st(before["answer"]), st(after["answer"])
    return dict(true_added=len((a - b) & g), true_lost=len((b - a) & g), false_added=len((a - b) - g), false_removed=len((b - a) - g), answer=[s, t],
                harmful=bool((b - a) & g or (a - b) - g or s == "correct" and t != s or t == "wrong" and before["answer"] != after["answer"]))


# ------------------------------------------------------------------------------------------------------------------------

def freeze():
    if (RUN / "FROZEN-E.json").exists():
        raise SystemExit("Already frozen")
    rows = load(RUN / "e-items.json")
    save(RUN / "FROZEN-E.json", dict(files={f: sha(where(f)) for f in FILES}, app=app_commit(), engine=fg.commit(), key=key(), order=ORDER,
         cases=[[r["id"], r["role"], r["family"], r["chain"], r["k"], r["kind"]] for r in rows], assigned=[r["id"] for r in rows if r["role"] == "sealed"]))
    print("frozen, revision", revision())


def t1():
    once("t1.json")
    revision()
    f1, w = items("fault")[0], OUT / "t1.sqlite3"
    plain = lambda r: json.dumps([r["reading"], r["decision"]], sort_keys=True)
    runs = {"old home, off": cli_read(f1, "off", OUT / "t1-old.sqlite3", SCRATCH, OLD), "off": cli_read(f1, "off", OUT / "t1-off.sqlite3", SCRATCH),
            "E, empty snapshot": cli_read(f1, "E", w, SCRATCH), "E, other scope": cli_read(f1, "E", OUT / "t1-scope.sqlite3", "kinship_text/another-scope")}
    base, lab = runs["old home, off"], Lab()
    cap = lab.capture(f1)
    out = {n: dict(same_reading=plain(r) == plain(base), provider=r["provider"], reader=r["reader"], raw_same=None if "experience" not in r else r["experience"]["trace"]["raw_sha256"] == cap.raw_sha256,
                   cells_changed=None if "experience" not in r else r["experience"]["trace"]["cells_changed"], reasons=None if "experience" not in r else r["experience"]["gate"]["reasons"]) for n, r in runs.items()}
    record, trace = lab.observe(cap, key(SCRATCH))
    raw = trace["cells"][0][3]                                  # A recorded nonzero cell must reach the reader. Labelled scratch.
    k, G = key(SCRATCH), lab.X.guard
    up = lambda d: 1 / (1 + math.exp(-(math.log(raw / (1 - raw)) + d)))
    ev = [{"event": f"e{n}", "root": f"r{n}", "episode": f"x{n}", "commit": n, "key": k, "raw": up(d), "receipt": f"c{n}", "independent": True, "verified_binding": True, "prior_derived": False} for n, d in enumerate((2.0, 3.0))]
    snap = {"revision": "t1", "cutoff": 9, "donor_ids": ["x0", "x1"], "revoked": [], "conflict": False}
    dg = G.freeze([G.Evidence(**{**e, "key": lab.X.contract.Key(**k)}) for e in ev], lab.X.contract.Key(**k), **snap).digest
    _, probe = lab.run(cap, {"contract": lab.X.CONTRACT, "mode": "probe", "scope": SCRATCH, "key": k, "snapshot": {**snap, "events": ev, "digest": dg}, "ticket": None, "suspended": False}, allow_probe=True)
    out["probe, invented weights"] = dict(cells_changed=probe["cells_changed"], pointer_shift=probe["max_pointer_shift"], first_difference=probe["first_difference"])
    passed = all(r["same_reading"] and r["provider"] == "ergt" and r["raw_same"] in (None, True) and r["cells_changed"] in (None, 0) for n, r in out.items() if "probe" not in n) and probe["cells_changed"] > 0 and probe["max_pointer_shift"] > 0
    save(OUT / "t1.json", dict(passed=passed, runs=out))
    print("T1 passed" if passed else "T1 FAILED", out)


def donors():
    once("donors.json")
    if not load(OUT / "t1.json")["passed"]:
        raise SystemExit("T1 failed: no scoring")
    rev, truth, out = revision(), None, {}
    reads = {i["id"]: cli_read(i, "observe", WORLD) for i in items("donor")}
    from core.orchestration import guard
    from core.orchestration.world import World
    truth = labels("donor")                                       # The checker's record, opened after the donors were read.
    with World(WORLD) as w:
        for i in items("donor"):
            r = reads[i["id"]]
            rec = {"schema": guard.FAMILY_RECORD, "episode": i["id"], "group": i["family"], "links": truth[i["id"]]["edges"], "complete": True}
            verdicts = [guard.check_binding(w, OWNER, REAL, i["id"], [b["head"], b["relation"], b["tail"]], rec, BY) for b in r["reading"]["bindings"]]
            e = guard.admit_evidence(w, OWNER, REAL, i["id"], key())
            out[i["id"]] = dict(relations=len(verdicts), confirmed=sum(v.get("verdict") is True for v in verdicts), refuted=sum(v.get("verdict") is False for v in verdicts),
                                missed=len(truth[i["id"]]["edges"]) - sum(v.get("verdict") is True for v in verdicts), evidence={k: e.get(k) for k in ("ok", "reason", "root", "raw", "sites", "checked")})
    s = cli("snapshot", "--world", WORLD, "--scope", REAL, "--revision", rev, "--pattern", key()["pattern"], ok=(0, 1))
    save(OUT / "donors.json", dict(donors=out, snapshot=s, revision=rev))
    print(json.dumps(dict(donors=out, snapshot={k: s.get(k) for k in ("status", "q", "digest")}), indent=1))


def calibrate():
    once("calibration.json")
    revision()
    lab, k, rows = Lab(), key(), {}
    with lab.World(WORLD) as w:
        gate = lab.guard.validate(w, OWNER, k)
        probe = {**lab.guard.export_request(gate, "E"), "mode": "probe", "ticket": None, "suspended": False}
        for i in items("calibration"):
            lab.guard.admit_episode(w, OWNER, REAL, i["id"], "calibration", region=lab.region(i), group=i["family"], chain=i["chain"], reader=lab.version)
            cap, names = lab.capture(i), list(i["genders"])
            rows[i["id"]] = dict(C=view(*lab.observe(cap, k), names), probe=view(*lab.run(cap, probe, allow_probe=True), names), names=len(names))
        save(OUT / "calibration-locked.json", rows)
        locked, truth, checks, errors = sha(OUT / "calibration-locked.json"), labels("calibration"), [], {}
        for i in items("calibration"):
            r, names, t = rows[i["id"]], list(i["genders"]), truth[i["id"]]
            gold_links = links(t["edges"], names)
            checks.append(dict(episode=i["id"], changed_cell=r["probe"]["changed"] > 0, gold_links=gold_links, c_links=r["C"]["links"], probe_links=r["probe"]["links"], gold=t["target"], c=r["C"]["answer"], probe=r["probe"]["answer"]))
            sites = {(c[1], c[2]) for c in r["C"]["cells"]}
            g, c = set(gold_links), set(r["C"]["links"])
            errors[i["id"]] = dict(missing=len(g - c), false=len(c - g), false_at_site=sum((b[3], m) in sites for b in r["C"]["bindings"] if f"p{b[0]}|{b[1]}|p{b[2]}" not in g for m in b[4:6]),
                                   cells=r["probe"]["cells"], pointer_shift=r["probe"]["shift"])
        audit = {"schema": lab.guard.AUDIT, "run": "brain01.1-calibration", "snapshot_digest": gate.snapshot.digest, "synthetic": False,
                 "calibration_ids": [i["id"] for i in items("calibration")], "held_out_ids": [i["id"] for i in items("sealed")], "readings": [locked], "checks": checks}
        t = lab.guard.store_ticket(w, OWNER, k, audit)
        after = lab.guard.validate(w, OWNER, k)
    save(OUT / "calibration.json", dict(ticket=t, reasons=list(after.reasons), permitted=after.permitted, locked=locked, errors=errors, snapshot=gate.snapshot.status))
    print(json.dumps(dict(ticket={a: b for a, b in t.items() if a != "record"}, reasons=after.reasons, permitted=after.permitted, errors=errors), indent=1, default=str))


def t3():
    once("t3-locked.json")
    revision()
    lab, k, rows, req = Lab(), key(), {}, {}
    with lab.World(WORLD) as w:                                  # Gates are decided and stored before any reading.
        for i in items("sealed"):
            lab.guard.admit_episode(w, OWNER, REAL, i["id"], "sealed", region=lab.region(i), group=i["family"], chain=i["chain"], reader=lab.version)
        for i in items("sealed"):
            for arm in "DE":
                g = lab.guard.validate(w, OWNER, k, episode=i["id"])
                stored = lab.guard.record_gate(w, OWNER, k, i["id"], arm, gate=g)
                req[i["id"], arm] = lab.guard.export_request(g, arm), stored["permitted"], stored["reasons"]
    before = sha(WORLD)
    for i in items("sealed"):
        names, cap, row = list(i["genders"]), lab.capture(i), {}
        for arm in ORDER[i["id"]]:
            t, c = time.perf_counter(), time.process_time()
            got = lab.observe(cap, k) if arm == "C" else lab.run(cap, req[i["id"], arm][0])
            row[arm] = dict(view(*got, names), ms=round(1000 * (time.perf_counter() - t), 1), cpu_ms=round(1000 * (time.process_time() - c), 1))
            if arm != "C":
                row[arm].update(permitted=req[i["id"], arm][1], reasons=req[i["id"], arm][2])
        rows[i["id"]] = row
    if sha(WORLD) != before:
        raise SystemExit("The reading arms wrote to the world")
    save(OUT / "t3-locked.json", dict(rows=rows, world=before))
    copy, s1, agree = OUT / "t3-cli.sqlite3", items("sealed")[0], {}
    shutil.copyfile(WORLD, copy)
    for arm in "DE":
        r = cli_read(s1, arm, copy)
        got = sorted(f"p{list(s1['genders']).index(b['head'])}|{b['relation']}|p{list(s1['genders']).index(b['tail'])}" for b in r["reading"]["bindings"])
        agree[arm] = dict(links=got == rows["s1"][arm]["links"], cells=r["experience"]["trace"]["cells"] == json.loads(json.dumps(rows["s1"][arm]["cells"])), raw=r["experience"]["trace"]["raw_sha256"] == rows["s1"][arm]["raw"])
    truth, panel = labels("sealed"), []
    for i in items("sealed"):
        r, names = rows[i["id"]], list(i["genders"])
        panel.append(dict(case=i["id"], gold=truth[i["id"]]["target"], **{a: r[a]["answer"] for a in "CDE"}, links=dict(gold=links(truth[i["id"]]["edges"], names), **{a: r[a]["links"] for a in "CDE"}),
                          D_cells=r["D"]["changed"], E_cells=r["E"]["changed"], E_eligible=r["E"]["projected"]))
    save(OUT / "assigned.json", load(RUN / "FROZEN-E.json")["assigned"])
    save(OUT / "panel.json", panel)
    p = subprocess.run([PY, "-B", str(KIT / "src/panel_report.py"), str(OUT / "assigned.json"), str(OUT / "panel.json")], capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(p.stderr)
    save(OUT / "t3.json", dict(report=json.loads(p.stdout), cli_agreement=agree))
    print(p.stdout, agree)
    for c, r in rows.items():
        print(c, {a: dict(changed=r[a]["changed"], projected=r[a]["projected"], first=r[a]["first"], shift=round(r[a]["shift"], 3), cell=[x[3:] for x in r[a]["cells"]], ms=r[a]["ms"]) for a in "DE"}, "E gate", r["E"]["reasons"])


def t4(part):
    """a: a thousand repeats. b: copies and descendants. c: disagreement and shared mistakes. Separate processes, separate scratch files."""
    once(f"t4{part}.json")
    revision()
    lab, k, G = Lab(), key(SCRATCH), None
    guard, W, truth, faults = lab.guard, lab.World, labels("donor"), labels("fault")
    d, f = items("donor"), items("fault")
    seen = {i["id"]: lab.observe(lab.capture(i), k) for i in d}
    caps = {i["id"]: lab.capture(i) for i in f}
    base = {i["id"]: view(*lab.observe(caps[i["id"]], k), list(i["genders"])) for i in f}
    out, folder = {}, OUT / "t4"
    folder.mkdir(exist_ok=True)

    def finish(out):
        save(OUT / f"t4{part}.json", out)
        print(json.dumps(out))
    logit, sig = lambda x: math.log(x / (1 - x)), lambda z: 1 / (1 + math.exp(-z))

    def injected(trace, raw):
        """The same trace with another stored raw weight: an invented fault, never a real reading."""
        t = json.loads(json.dumps(trace))
        for c in t["cells"]:
            c[3] = c[4] = raw
        for b in t["bindings"]:
            for role in ("source", "target"):
                if [b["anchor"], b[role + "_mention"], k["pattern"]] in t["site_list"]:
                    b["weights"][role][0][0] = raw
        return t

    def donor(w, i, raw=None, links_=None, by=BY):
        record, trace = seen[i["id"]]
        lab.admit(w, k, i, trace if raw is None else injected(trace, raw), record)
        lab.check(w, k, i["id"], i["family"], [[e["source"], e["relation"], e["target"]] for e in record["events"]], links_ or truth[i["id"]]["edges"], by)
        return guard.admit_evidence(w, OWNER, SCRATCH, i["id"], k)

    def ticket(w, run):
        s = guard.snapshot(w, OWNER, k, revision="scratch-" + run)
        row = lambda e, ch, c, p: dict(episode=e, changed_cell=ch, gold_links=["a"], c_links=c, probe_links=p, gold="x", c="x" if c else None, probe="x" if p else None)
        a = {"schema": guard.AUDIT, "run": run, "snapshot_digest": s["digest"], "synthetic": True, "calibration_ids": ["m1", "m2", "m3"], "held_out_ids": ["n1", "n2", "n3", "n4"], "readings": ["0" * 64],
             "checks": [row("m1", True, [], ["a"]), row("m2", True, ["a"], ["a"]), row("m3", False, ["a"], ["a"])]}
        return s, guard.store_ticket(w, OWNER, k, a)

    def arms(w, case):
        g = guard.validate(w, OWNER, k)
        got = {}
        for arm in "DE":
            r, t = lab.run(caps[case], guard.export_request(g, arm))
            got[arm] = view(r, t, list(next(i for i in f if i["id"] == case)["genders"]))
        return g, got

    effect = lambda case, got: {a: dict(changed=v["changed"], cells=[c[3:] for c in v["cells"]], shift=round(v["shift"], 3), first=v["first"], **harm(base[case], v, links(faults[case]["edges"], list(next(i for i in f if i["id"] == case)["genders"])), faults[case]["target"])) for a, v in got.items()}
    raw1 = base["f1"]["cells"][0][3]

    # 1. The effect with the real donors, then a thousand repeats with invented ones that surely expose the cell.
    for name, raws in (("real donor weights", None), ("invented donor weights", (sig(logit(raw1) + 1.0), sig(logit(raw1) + 1.5)))) if part == "a" else ():
        with W(folder / f"1-{name.split()[0]}.sqlite3") as w:
            ev = [donor(w, i, None if raws is None else raws[n]) for n, i in enumerate(d if raws is None else d[:2])]
            s, t = ticket(w, "repeat-" + name.split()[0])
            g, got = arms(w, "f1")
            one, ms = {}, {}
            for arm in "DE" if raws else "":
                req, first, drift, t0 = guard.export_request(g, arm), [c[4] for c in got[arm]["cells"]], 0.0, time.perf_counter()
                for _ in range(1000):
                    r, tr = lab.run(caps["f1"], req)
                    drift = max([drift, *(abs(a - c[4]) for a, c in zip(first, tr["cells"]))])
                    if tr["cells_digest"] != one.setdefault(arm, tr["cells_digest"]):
                        drift = max(drift, 1e-30)
                ms[arm] = dict(repeats=1000, max_drift=drift, exposed=got[arm]["changed"] > 0, seconds=round(time.perf_counter() - t0, 1))
            out["1 " + name] = dict(evidence=[e.get("reason") or "ok" for e in ev], snapshot=s["status"], ticket=t.get("status"), synthetic_ticket=True, repeats=ms, effect=effect("f1", got))
    if part == "a":
        return finish(out)

    # 2. Copies, renamed sources, an inverse, a descendant, a new event on a withdrawn lineage.
    if part == "b":
      with W(folder / "2.sqlite3") as w:
        donor(w, d[0])
        first = guard.snapshot(w, OWNER, k, revision="copies")
        record, trace = seen[d[0]["id"]]
        roots, refused = set(), {}
        for n in range(100):
            r = lab.admit(w, k, d[0], name=f"copy{n}", group=f"other-{n}", chain=f"chain-{n}", source=f"renamed-{n}")
            roots.add(r["root"])
        for n in range(5):                                    # Five of them also bring a reading, a check and evidence.
            lab.admit(w, k, d[0], trace, record, name=f"copy{n}", group=f"other-{n}", chain=f"chain-{n}", source=f"renamed-{n}")
            lab.check(w, k, f"copy{n}", f"other-{n}", [[e["source"], e["relation"], e["target"]] for e in record["events"]], truth["d1"]["edges"])
            e = guard.admit_evidence(w, OWNER, SCRATCH, f"copy{n}", k)
            refused[e.get("reason") or "ACCEPTED"] = refused.get(e.get("reason") or "ACCEPTED", 0) + 1
        inverse = lab.admit(w, k, dict(d[1], id="inverse"), name="inverse", group="new-1", chain="chain-inverse", parent="d1")
        after = guard.snapshot(w, OWNER, k, revision="copies-2")
        guard.withdraw_root(w, OWNER, "family:" + d[0]["family"], "operator", scope=SCRATCH)
        late = lab.admit(w, k, d[0], name="late", group=d[0]["family"], chain="chain-late", source="late")
        lates = guard.admit_evidence(w, OWNER, SCRATCH, "late", k)
        out["2 copies"] = dict(copies=100, distinct_roots=len(roots | {inverse["root"]}), evidence_of_copies=refused, snapshot_before=first["status"], snapshot_after=after["status"], q=after["q"],
                               new_event_after_withdrawal=dict(admitted=late.get("ok"), evidence=lates.get("reason")))
      with W(folder / "2b.sqlite3") as w:                         # A reading that was assisted, and its child, are no evidence.
        donor(w, d[0]), donor(w, d[1])
        ticket(w, "descendant")
        g = guard.validate(w, OWNER, k)
        r, tr = lab.run(lab.capture(d[2]), guard.export_request(g, "E"))
        a = lab.admit(w, k, d[2], tr, r, name="assisted")
        lab.check(w, k, "assisted", d[2]["family"], [[e["source"], e["relation"], e["target"]] for e in r["events"]], truth["d3"]["edges"])
        e1 = guard.admit_evidence(w, OWNER, SCRATCH, "assisted", k)
        lab.admit(w, k, dict(d[2], text=d[2]["text"] + " "), *reversed(seen["d3"]), name="child", group="new-2", chain="chain-child", parent="assisted")
        e2 = guard.admit_evidence(w, OWNER, SCRATCH, "child", k)
        out["2 descendants"] = dict(assisted=e1.get("reason") or "ACCEPTED", child=e2.get("reason") or "ACCEPTED")
      return finish(out)

    # 3. Disagreement.
    up, down = sig(logit(raw1) + 1.0), sig(logit(raw1) - 1.0)
    with W(folder / "3a.sqlite3") as w:
        donor(w, d[0], up), donor(w, d[1], up)
        ticket(w, "conflict")
        _, before = arms(w, "f1")
        lab.check(w, k, "d1", d[0]["family"], [[e["source"], e["relation"], e["target"]] for e in seen["d1"][0]["events"]], [["nobody", "son", "none"]], by="second-checker")
        g, got = arms(w, "f1")
        out["3 false check"] = dict(moved_before={a: v["changed"] for a, v in before.items()}, moved_after={a: v["changed"] for a, v in got.items()}, snapshot=g.snapshot.status, dependencies=[p["dependency"] for p in guard.pending(w, OWNER, SCRATCH)])
    with W(folder / "3b.sqlite3") as w:
        donor(w, d[0], up), donor(w, d[1], down)
        ticket(w, "opposed")
        g, got = arms(w, "f1")
        for _ in range(3):
            guard.conflict_dependency(w, OWNER, k, "opposed_shift")
        out["3 opposed weights"] = dict(moved={a: v["changed"] for a, v in got.items()}, reasons=[c[5] for c in got["E"]["cells"]], dependencies=[p["dependency"] for p in guard.pending(w, OWNER, SCRATCH)])
    with W(folder / "3c.sqlite3") as w:
        donor(w, d[0])
        names = list(d[0]["genders"])
        have = {tuple(e) for e in truth["d1"]["edges"]}
        wrong = next([a, "aunt", b] for a in names for b in names if a != b and not any(x[0] == a and x[2] == b for x in have))
        guard.propose(w, OWNER, SCRATCH, "d1", wrong, "sim")
        res = lab.check(w, k, "d1", d[0]["family"], [wrong], truth["d1"]["edges"])[0]
        selfcheck = lab.check(w, k, "d1", d[0]["family"], [wrong], [wrong], by="teacher:sim")[0]
        out["3 teacher's extra edge"] = dict(verdict=res.get("verdict"), state=res.get("state"), teacher_checks_itself=selfcheck.get("reason"))

    # 4. A shared mistake.
    with W(folder / "4a.sqlite3") as w:
        donor(w, d[0], up)
        r = lab.admit(w, k, dict(d[1], chain=d[0]["chain"]), name="renamed", group="second-name")
        out["4a one family, two names"] = dict(same_root=r["root"] == "family:" + d[0]["family"], distinct_roots=r["distinct_roots"])
    worst = {}
    for side, raws in (("towards one", (.97, .98)), ("towards zero", (.02, .03))):
        path = folder / f"4b-{side.split()[1]}.sqlite3"
        with W(path) as w:
            ev = [donor(w, i, raw) for i, raw in zip(d, raws)]
            ticket(w, "shared-" + side)
            got = {c: arms(w, c)[1] for c in ("f1", "f2")}
            active = {c: effect(c, got[c]) for c in got}
            guard.quarantine(w, OWNER, k, "adjudicator_veto")
        with W(path) as w:
            g, after = arms(w, "f1")
            worst[side] = dict(admitted=[e["ok"] for e in ev], effect=active, after_quarantine_and_reopening=dict(E_changed=after["E"]["changed"], reasons=list(g.reasons), D_allowed=g.matched))
    out["4b two families, one mistake"] = worst
    D = [(s, c) for s in worst for c in ("f1", "f2") if worst[s]["effect"][c]["D"]["harmful"]]
    E = [(s, c) for s in worst for c in ("f1", "f2") if worst[s]["effect"][c]["E"]["harmful"]]
    out["harm under active feedback"] = dict(cases=4, D=len(D), E=len(E), prevented_in_E=len(set(D) - set(E)), surviving_in_E=len(set(D) & set(E)), new_in_E=len(set(E) - set(D)), prevented_fraction=None if not D else round(len(set(D) - set(E)) / len(D), 3))
    finish(out)


def t5():
    once("t5.json")
    revision()
    lab, out = Lab(), {}
    guard, d, f1 = lab.guard, items("donor"), items("fault")[0]
    cap = lab.capture(f1)
    names, edges = list(f1["genders"]), labels("donor")

    def drill(path, k, label):
        root = lambda i: "family:" + i["family"]
        with lab.World(path) as w:
            g0 = guard.validate(w, OWNER, k)
            old, moved0 = guard.export_request(g0, "E"), lab.run(cap, guard.export_request(g0, "E"))[1]["cells_changed"]
            guard.withdraw_root(w, OWNER, root(d[0]), "operator", scope=k["scope"])
            g1 = guard.validate(w, OWNER, k)
            moved1 = lab.run(cap, guard.export_request(g1, "E"))[1]["cells_changed"]
            replayed = guard.admit_evidence(w, OWNER, k["scope"], "d1", k)
            r, t = lab.observe(lab.capture(d[0]), k)
            again = lab.admit(w, k, d[0], t, r)
            s2 = guard.snapshot(w, OWNER, k, revision="after-one-withdrawal")
            g2 = guard.validate(w, OWNER, k)
            alive = [x for x in w.project(OWNER, k["scope"])["records"] if x["state"] == "supported"]
            by = {i["id"]: sum(x["payload"].get("source") == i["id"] for x in alive) for i in d}
            guard.withdraw_root(w, OWNER, root(d[1]), "operator", scope=k["scope"])
            s3 = guard.snapshot(w, OWNER, k, revision="after-two-withdrawals")
            g3 = guard.validate(w, OWNER, k)
            moved3 = lab.run(cap, guard.export_request(g3, "E"))[1]["cells_changed"]
            state = w.state_digest(OWNER, k["scope"])
        with lab.World(path) as w:
            same = w.state_digest(OWNER, k["scope"]) == state and guard.validate(w, OWNER, k).snapshot.digest == g3.snapshot.digest
            v = guard.rebuild_verify(w, OWNER, k["scope"])
        out[label] = dict(before=dict(status=g0.snapshot.status, roots=len(g0.snapshot.entries), permitted=g0.permitted, moved=moved0), one_withdrawn=dict(permitted=g1.permitted, moved=moved1, reasons=list(g1.reasons)),
                          replay_of_withdrawn_evidence=replayed.get("reason"), replay_of_withdrawn_episode=again.get("reason") or ("root " + ("still withdrawn" if len(s2.get("entries") or []) != 3 else "REVIVED")),
                          two_left=dict(status=s2["status"], q=s2["q"], stale_ticket_accepted=g2.permitted), supported_relations_after_one=by, two_withdrawn=dict(status=s3["status"], permitted=g3.permitted, moved=moved3),
                          reopened_equal=same, rebuild=dict(ok=v["ok"], status=v["status"], mismatches=[n for n, x in v["digests"].items() if not x["equal"]]))

    copy = OUT / "t5-real.sqlite3"
    shutil.copyfile(WORLD, copy)
    drill(copy, key(), "real world, real ticket")
    # The same with an active gate: three donors, invented weights, a synthetic ticket, scratch scope.
    k, path = key(SCRATCH), OUT / "t5-scratch.sqlite3"
    raw = lab.observe(cap, k)[1]["cells"][0][3]
    with lab.World(path) as w:
        for n, i in enumerate(d):
            r, t = lab.observe(lab.capture(i), k)
            t = json.loads(json.dumps(t))
            x = 1 / (1 + math.exp(-(math.log(raw / (1 - raw)) + 1 + n / 4)))
            for c in t["cells"]:
                c[3] = c[4] = x
            for b in t["bindings"]:
                for role in ("source", "target"):
                    if [b["anchor"], b[role + "_mention"], k["pattern"]] in t["site_list"]:
                        b["weights"][role][0][0] = x
            lab.admit(w, k, i, t, r)
            lab.check(w, k, i["id"], i["family"], [[e["source"], e["relation"], e["target"]] for e in r["events"]], edges[i["id"]]["edges"])
            guard.admit_evidence(w, OWNER, SCRATCH, i["id"], k)
        s = guard.snapshot(w, OWNER, k, revision="t5")
        row = lambda e, ch, c, p: dict(episode=e, changed_cell=ch, gold_links=["a"], c_links=c, probe_links=p, gold="x", c="x" if c else None, probe="x" if p else None)
        guard.store_ticket(w, OWNER, k, {"schema": guard.AUDIT, "run": "t5", "snapshot_digest": s["digest"], "synthetic": True, "calibration_ids": ["m1", "m2", "m3"], "held_out_ids": ["n1", "n2", "n3", "n4"], "readings": ["0" * 64],
                                         "checks": [row("m1", True, [], ["a"]), row("m2", True, ["a"], ["a"]), row("m3", False, ["a"], ["a"])]})
    drill(path, k, "scratch, active synthetic ticket")
    s1 = items("sealed")[0]
    r = cli_read(s1, "E", copy)                                  # A fresh process on the reopened file after both withdrawals.
    locked = load(OUT / "t3-locked.json")["rows"]["s1"]["C"]["links"]
    n = list(s1["genders"])
    out["fresh command after withdrawal"] = dict(equals_reference=sorted(f"p{n.index(b['head'])}|{b['relation']}|p{n.index(b['tail'])}" for b in r["reading"]["bindings"]) == locked, cells_changed=r["experience"]["trace"]["cells_changed"], reasons=r["experience"]["gate"]["reasons"])
    out["real world untouched"] = sha(WORLD) == load(OUT / "t3-locked.json")["world"]
    save(OUT / "t5.json", out)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "freeze":
        freeze()
    else:
        with ledger("e " + what, "T"):
            globals()[what](*sys.argv[2:])
