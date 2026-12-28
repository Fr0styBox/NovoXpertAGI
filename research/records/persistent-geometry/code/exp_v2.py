"""Persistent ERGT pilot v2: five mechanism experiments plus fair timing.

Frozen checkpoint, CPU, one thread, dev splits only, no training, no labels in any
model input. Uses the staged candidate package (opt-in hooks) from pilot v1.
Usage: python -B exp_v2.py <experiment> <out.json>

Edited for publication: folders come from environment variables, and the engine package has its public name.
  PILOT_HELPERS  folder of the helpers a3.py (loader, digests) and winram.py (peak memory), not published
  PILOT_STUDY    folder of the ERGT study with the trained checkpoint and the development problems
  PILOT_ENGINE   engine copy with engine-hook.diff applied and the four modules beside physics_core.py
  PILOT_SCRATCH  folder for temporary files
"""
import json, math, os, sys, time, statistics
sys.path.insert(0, os.environ["PILOT_HELPERS"])
import a3, winram

ROOT = os.environ["PILOT_STUDY"]
ENGINE = os.environ["PILOT_ENGINE"]
os.chdir(ROOT)
E = a3.Engine(ROOT, ENGINE)
torch = E.torch
from ergt.core import physics_core
from ergt.core.persistent_pilot import (Pilot, Hooks, parse, chart_plan, chart_ids, _fp, GAIN,
                                            WORLDS, MAX_ROWS)
from ergt.core.field_memory import ScopedLedger, capture, inject, load_snapshot

SCR = os.path.join(os.environ["PILOT_SCRATCH"], f"p{os.getpid()}")
os.makedirs(SCR, exist_ok=True)
P = Pilot(E, SCR)
REL = [_fp("raises"), _fp("shifts"), _fp("keeps")]


def xin(ids):
    return {"raw_token_ids": torch.tensor([list(ids)], dtype=torch.int64),
            "valid_token_mask": torch.ones((1, len(ids)), dtype=torch.bool)}


class EdgeHooks(Hooks):
    """Records the clean Eq. 8 value and the fused value at nominated keys."""
    def edge_update(self, em):
        self.before = {k: float(em[0, k[0], k[1], k[2]]) for k in self.prior}
        out = super().edge_update(em)
        self.after = {k: float(out[0, k[0], k[1], k[2]]) for k in self.prior}
        return out


def run(ids, prior=None, residual=None):
    h = EdgeHooks(residual, prior)
    with physics_core.PilotScope(h):
        out = E.model(**xin(ids))
    assert (h.pre, h.post, h.edge_calls) == (1, 1, 1)
    return out, h


def events_of(out, ids):
    edges, src, pair, bounds = E.decode(out)
    return edges, (src, pair, bounds)


def digest_out(out):
    return a3.values_hash(torch, out, [["psi"], ["world_edge_weight"], ["world_program_mask"],
                                       ["event_presence"], ["event_world_gate"]])[0]


# ------------------------------------------------------------------ E2-E4
def flip_action(f):
    a1, a11 = _fp("action_1"), _fp("action_11")
    f = list(f)
    f[3] = a1 if f[3] != a1 else a11
    return tuple(f)


def flip_relation(f):
    f = list(f)
    f[1] = REL[(REL.index(f[1]) + 1) % 3]
    return tuple(f)


def diag(clean, proj):
    """Downstream changes in the old region caused by the edge prior."""
    def cnt(key, thr=None):
        a, b = clean[key][0], proj[key][0]
        if thr is not None:
            a, b = a > thr, b > thr
        return int((a != b).sum())
    return dict(
        weight_max_change=float((clean["world_edge_weight"] - proj["world_edge_weight"]).abs().max()),
        weight_cells_changed=cnt("world_edge_weight"),
        topk_changes=cnt("world_sparse_weight", 0.0),
        cone_changes=cnt("world_cone", 0.5),
        program_mask_changes=cnt("world_program_mask"),
        length_cells_changed=cnt("world_edge_length"),
        gate_max_change=float((clean["event_world_gate"] - proj["event_world_gate"]).abs().max()),
        presence_max_change=float((clean["event_presence"] - proj["event_presence"]).abs().max()),
        program_weight_max_change=float((clean["program_world_edge_weight"] -
                                         proj["program_world_edge_weight"]).abs().max()),
    )


def edge_case(row):
    meta, x = E.case("dev_short", row)
    doc = parse(x["raw_token_ids"][0].tolist())
    plan = chart_plan(doc)
    cq, cr = list(plan)[:2]
    qf = [doc.facts[j] for j in plan[cq]]
    rf = [doc.facts[j] for j in plan[cr]]
    q_ids, r_ids = chart_ids(doc, qf), chart_ids(doc, rf)
    fs = len(doc.head)
    t = qf[0]                      # fixed rule: first fact of the old region
    pq = (fs, fs + 2)              # its source/target occurrence in Q
    hx, hy = 1 + doc.entities.index(t[0]), 1 + doc.entities.index(t[2])
    donors = {"D1": chart_ids(doc, [flip_action(t)]), "D2": chart_ids(doc, [flip_relation(t)])}
    keep = ["world_edge_weight", "world_sparse_weight", "world_cone", "world_program_mask",
            "world_edge_length", "event_world_gate", "event_presence", "program_world_edge_weight"]
    with torch.inference_mode():
        qo, _ = run(q_ids)
        q_clean = {k: qo[k].clone() for k in keep}
        q_dig = digest_out(qo)
        q_edges, q_bind = events_of(qo, q_ids)
        ro, _ = run(r_ids)
        r_edges, _ = events_of(ro, r_ids)
        obs = {}
        def observe(o, occ):
            em = o["world_edge_weight"][0]
            return {("occ", w): float(em[w, occ[0], occ[1]]) for w in range(WORLDS)} | \
                   {("hdr", w): float(em[w, hx, hy]) for w in range(WORLDS)}
        obs["Q"] = observe(qo, pq)
        for d, ids in donors.items():
            do, _ = run(ids)
            obs[d] = observe(do, (fs, fs + 2))
        scope, other = "ep|scope", "ep|unrelated"

        def ledger_for(state):
            led = ScopedLedger()
            led.replace("Q", {(scope, w, f"{kind}|X", f"{kind}|Y"): (v, 1.0)
                              for (kind, w), v in obs["Q"].items()})
            if state in ("D1", "D2", "wrong_scope", "D1->D2", "retract"):
                seq = {"D1": ["D1"], "D2": ["D2"], "wrong_scope": ["D1"], "D1->D2": ["D1", "D2"],
                       "retract": ["D1", "D2", None]}[state]
                sc = other if state == "wrong_scope" else scope
                for d in seq:
                    if d is None:
                        led.retract("D")
                    else:
                        led.replace("D", {(sc, w, f"{kind}|X", f"{kind}|Y"): (v, 1.0)
                                          for (kind, w), v in obs[d].items()})
            return led

        def prior_from(led):
            pr = {}
            for kind, (i, j) in (("occ", pq), ("hdr", (hx, hy))):
                for w in range(WORLDS):
                    key = (scope, w, f"{kind}|X", f"{kind}|Y")
                    if led.estimate(key, exclude="Q") is not None:
                        pr[(w, i, j)] = led.estimate(key)
            return pr

        def solve(edges_q, bind):
            edges = list(edges_q) + list(r_edges)
            rep = E.joined(edges, bind[0], bind[1], bind[2])
            return rep["decision"], rep["costs"]

        base_dec = solve(q_edges, q_bind)
        res = dict(row=row, gold=meta["gold"], q_tokens=len(q_ids), base_decision=base_dec[0],
                   base_costs=base_dec[1], fact_flips={"D1": "action", "D2": "relation"},
                   donor_obs_differs={d: obs[d] != obs["Q"] for d in donors}, states={})
        for state in ("none", "D1", "D2", "D1->D2", "retract", "wrong_scope"):
            led = ledger_for(state)
            pr = prior_from(led)
            if not pr:
                res["states"][state] = dict(fused=0, digest_equals_clean=True, decision=base_dec[0],
                                            costs=base_dec[1])
                continue
            po, h = run(q_ids, prior=pr)
            expected = {}
            for kind, (i, j) in (("occ", pq), ("hdr", (hx, hy))):
                for w in range(WORLDS):
                    d = {"D1": "D1", "D2": "D2", "D1->D2": "D2"}[state]
                    expected[(w, i, j)] = float(torch.tensor((obs["Q"][(kind, w)] + obs[d][(kind, w)]) / 2,
                                                             dtype=torch.float32))
            exact = all(h.after[k] == expected[k] for k in pr)
            local_ok = all(abs(h.before[k] - (obs["Q"][("occ" if k[1:] == pq else "hdr", k[0])])) == 0 for k in pr)
            p_edges, p_bind = events_of(po, q_ids)
            dec = solve(p_edges, p_bind)
            dg = digest_out(po)
            # Clean rebuild: fresh ledger from the current lineages only, fresh forward.
            led2 = ledger_for(state)
            po2, _ = run(q_ids, prior=prior_from(led2))
            rebuild_equal = digest_out(po2) == dg
            ev_changed = [(e.source, e.target, e.relation, e.action) for e in p_edges] != \
                         [(e.source, e.target, e.relation, e.action) for e in q_edges]
            res["states"][state] = dict(fused=len(pr), fused_value_exact=exact, local_value_matches_clean=local_ok,
                                        mean_abs_fused_shift=statistics.mean(abs(h.after[k] - h.before[k]) for k in pr),
                                        **diag(q_clean, {k: po[k] for k in keep}),
                                        q_events_changed=ev_changed, decision=dec[0], costs=dec[1],
                                        digest_equals_clean=dg == q_dig, rebuild_equal=rebuild_equal)
            del po, po2
        return res


# ------------------------------------------------------------------ E1
def relational_rows(out, ids, doc, facts, anchors_pos):
    """m_i = sum_f w_f [psi(rel_f) + psi(action_f) + s psi(other_f)] / sum_f w_f, fixed, untrained."""
    psi = out["psi"][0]
    em = out["world_edge_weight"][0]
    fs = len(doc.head)
    rows = {}
    for anchor, ent in anchors_pos:
        acc, tot = torch.zeros_like(psi[0]), 0.0
        for n, f in enumerate(facts):
            p = fs + 9 * n
            for off, sign, other in ((0, 1.0, 2), (2, -1.0, 0)):
                if f[off] == ent:
                    w = float(em[:, p, p + 2].mean())
                    acc += w * (psi[p + 1] + psi[p + 3] + sign * psi[p + other])
                    tot += w
        if tot > 0:
            rows[anchor] = acc / tot
    return rows


def memory_case(base_row):
    _, xa = E.case("dev_short", base_row)
    _, xb = E.case("dev_short", base_row + 2)
    ma, _ = E.case("dev_short", base_row)
    mb, _ = E.case("dev_short", base_row + 2)
    da, db = parse(xa["raw_token_ids"][0].tolist()), parse(xb["raw_token_ids"][0].tolist())
    assert da.head == db.head and da.question == db.question
    diff = [j for j in range(len(da.facts)) if da.facts[j] != db.facts[j]]
    common = [j for j in range(len(da.facts)) if da.facts[j] == db.facts[j]]
    q_ids = chart_ids(da, [da.facts[j] for j in common])
    fs = len(da.head)
    hpos = {e: 1 + i for i, e in enumerate(da.entities)}
    q_ents = {t for j in common for t in (da.facts[j][0], da.facts[j][2])} | {t for t in da.question if t in hpos}
    scope = "t1|scope"
    with torch.inference_mode():
        hist = {}
        for tag, doc in (("a", da), ("b", db)):
            facts = [doc.facts[j] for j in diff]
            ids = chart_ids(doc, facts)
            o, _ = run(ids)
            ents = sorted({t for f in facts for t in (f[0], f[2]) if t in q_ents}, key=lambda e: hpos[e])[:MAX_ROWS]
            occ = []
            for e in ents:
                n, off = next((n, off) for n, f in enumerate(facts) for off in (0, 2) if f[off] == e)
                occ.append((f"{scope}|{e}", fs + 9 * n + off))
            tok = {a: o["psi"][0][p].clone() for a, p in occ}
            rel = relational_rows(o, ids, doc, facts, [(f"{scope}|{e}", e) for e in ents])
            edges, _ = events_of(o, ids)
            ev = [(fs + 9 * diff[0], e) for e in edges]  # imported events (ordering irrelevant for the solver)
            snaps = {}
            for kind, rows in (("token", tok), ("relational", rel)):
                keys = [a for a, _ in occ if a in rows]
                t = torch.stack([rows[k] for k in keys]).unsqueeze(0).contiguous()
                snaps[kind] = capture(t, scope=scope, episode=f"donor_{tag}", rows={i: k for i, k in enumerate(keys)})
            hist[tag] = dict(snaps=snaps, events=edges)
        res = dict(base_row=base_row, changed_facts=len(diff),
                   representation_differs={k: hist["a"]["snaps"][k]["rows"] != hist["b"]["snaps"][k]["rows"]
                                           for k in ("token", "relational")}, arms={})
        gold = {"a": ma["gold"], "b": mb["gold"]}

        def arm(tag, kind, gain, sc, imports):
            snap = hist[tag]["snaps"][kind] if kind else None
            rows = {hpos[int(k.rsplit("|", 1)[1])]: k for k in snap["rows"]} if snap else {}
            def residual(z):
                return z if snap is None else inject(z, snap, scope=sc, episode="query", rows=rows, strength=gain)
            o, h = run(q_ids, residual=residual)
            edges, (src, pair, bounds) = events_of(o, q_ids)
            if imports:
                edges = list(edges) + list(hist[tag]["events"])
            rep = E.joined(edges, src, pair, bounds)
            return rep["decision"], h.post_psi
        for tag in ("a", "b"):
            out = {}
            ref_dec, ref_psi = arm(tag, None, 0, scope, False)
            out["empty"] = ref_dec
            for kind in ("token", "relational"):
                d, p = arm(tag, kind, GAIN, scope, False)
                out[f"field_only_{kind}"] = d
                out[f"field_only_{kind}_effect"] = float((p - ref_psi).abs().max())
                d, _ = arm(tag, kind, GAIN, "other|scope", False)
                out[f"wrong_scope_{kind}"] = d
            d0, p0 = arm(tag, None, 0, scope, True)
            out["imports_only"] = d0
            for kind in ("token", "relational"):
                d, p = arm(tag, kind, GAIN, scope, True)
                out[f"imports_plus_{kind}"] = d
                out[f"imports_plus_{kind}_effect"] = float((p - p0).abs().max())
            out["gold"] = gold[tag]
            res["arms"][tag] = out
        return res


# ------------------------------------------------------------------ E5
def connected_case(split, row):
    meta, x = E.case(split, row)
    doc = parse(x["raw_token_ids"][0].tolist())
    plan = chart_plan(doc)
    mid = len(doc.facts) // 2               # fixed rule: middle fact, action token edit
    ids = list(x["raw_token_ids"][0].tolist())
    fs = len(doc.head)
    ids[fs + 9 * mid + 3] = flip_action(doc.facts[mid])[3]
    xe = xin(ids)
    with torch.inference_mode():
        t = time.perf_counter(); c = time.process_time()
        st = P.build(x, [])
        build_t = (time.perf_counter() - t, time.process_time() - c)
        s0 = P.inspect(st)
        deg = {}
        for name in st["store"].regions:
            for a in st["store"].regions[name].anchors:
                deg[a] = deg.get(a, 0) + 1
        out = dict(split=split, row=row, tokens=meta["n"], hops=meta["hops"], charts=len(plan),
                   max_anchor_degree=max(deg.values()), mean_anchor_degree=statistics.mean(deg.values()),
                   initial_decision=s0["target"]["decision"], gold=meta["gold"],
                   build_wall_s=round(build_t[0], 3), edits=[])
        for k, xx in (("edit", xe), ("restore", x)):
            t = time.perf_counter(); c = time.process_time()
            w = P.replace(st, {a: v.clone() for a, v in xx.items()})
            inc_t = (time.perf_counter() - t, time.process_time() - c)
            got = P.inspect(st)
            t = time.perf_counter()
            ref = P.inspect(P.build({a: v.clone() for a, v in xx.items()}, []))
            reb_t = time.perf_counter() - t
            diff = [k2 for k2 in got if k2 != "retained_bytes" and got[k2] != ref[k2]]
            out["edits"].append(dict(step=k, work=w, inc_wall_s=round(inc_t[0], 3), rebuild_wall_s=round(reb_t, 3),
                                     diff_vs_rebuild=diff, decision=got["target"]["decision"],
                                     restored_initial=[k2 for k2 in got if k2 != "retained_bytes" and got[k2] != s0[k2]] == [] if k == "restore" else None))
        return out


# ------------------------------------------------------------------ E6
def timing_case(split, row, reps=3):
    meta, x = E.case(split, row)
    full_c, split_c = [], []
    with torch.inference_mode():
        for _ in range(reps):
            c = time.process_time()
            r1 = E.joined(*E.decode(E.model(**{a: v.clone() for a, v in x.items()})))
            full_c.append(time.process_time() - c)
            c = time.process_time()
            st = P._build_store([("p", x)])
            j, _ = P._evaluate(st, "p")
            split_c.append(time.process_time() - c)
    return dict(split=split, row=row, tokens=meta["n"], full_cpu_s=statistics.median(full_c),
                split_cpu_s=statistics.median(split_c), same_graph=r1["graph_sha256"] == j["report"]["graph_sha256"],
                same_decision=r1["decision"] == j["report"]["decision"], charts=j["windows"],
                max_chart=j["max_window"])


def peak_case(split, row, mode):
    meta, x = E.case(split, row)
    with torch.inference_mode():
        if mode == "full":
            r = E.joined(*E.decode(E.model(**x)))
        else:
            st = P._build_store([("p", x)])
            r = P._evaluate(st, "p")[0]["report"]
    return dict(split=split, row=row, tokens=meta["n"], mode=mode, decision=r["decision"],
                peak_mib=winram.peak_mib())


if __name__ == "__main__":
    which, outp = sys.argv[1], sys.argv[2]
    t0 = time.perf_counter()
    if which == "edge":
        res = [edge_case(r) for r in (48, 54, 60, 66, 72, 78, 84, 90, 100, 110)]
    elif which == "memory":
        res = [memory_case(b) for b in (48, 54, 60, 66, 72, 78)]
    elif which == "connected":
        res = [connected_case("dev_short", 100), connected_case("dev_long", 0),
               connected_case("dev_long", 16), connected_case("dev_long", 200), connected_case("dev_long", 300)]
    elif which == "timing":
        res = [timing_case(s, r) for s, r in (("dev_short", 52), ("dev_short", 48), ("dev_short", 49),
                                                ("dev_short", 100), ("dev_short", 101), ("dev_long", 0),
                                                ("dev_long", 200), ("dev_long", 300))]
    elif which.startswith("peak"):
        _, split, row, mode = which.split(":")
        res = peak_case(split, int(row), mode)
    json.dump(dict(experiment=which, elapsed_s=round(time.perf_counter() - t0, 2), results=res,
                   counters=P.counters), open(outp, "w"), indent=1, default=str)
    print("done", which, round(time.perf_counter() - t0, 1))
