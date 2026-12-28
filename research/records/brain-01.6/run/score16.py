"""Evaluator. Replies and references are opened here, after the lock. python -B study16.py score"""
from common16 import *
from collections import Counter, defaultdict
from routing import disposition
from study16 import BANKS, COMPARE, study, views_of, settle, inverse
CHECKERS = dict(right=0.0, five=0.05, flipped=1.0)
MOVES = ("right>right", "wrong>right", "open>right", "right>wrong", "right>open", "open>wrong", "wrong>wrong", "wrong>open", "open>open", "unsupported accept", "unsupported open")


def grade(a, ref):
    return "open" if a is None else "right" if a == ref else "wrong"


def move(before, after, ref):
    return ("unsupported accept" if after is not None else "unsupported open") if ref is None else grade(before, ref) + ">" + grade(after, ref)


def value(a, ref):
    """Right minus wrong; any answer to an unsupported question is wrong."""
    return 0 if a is None else 1 if a == ref else -1


def fixture():
    """P1 -son-> P2 -son-> P3: the grandson link is true, yet no sentence says it. A direct-support question gets NO, and only that link goes."""
    stated = {(0, 1, "son"), (1, 2, "son")}
    derived = solve(stated, (0, 2), RULES)["answer"]
    emitted = stated | {(0, 2, "grandson")}
    return dict(derivable=derived == "grandson", directly_supported=(0, 2, "grandson") in stated, answer_survives_the_removal=solve(emitted - {(0, 2, "grandson")}, (0, 2), RULES)["answer"] == "grandson")


def main(folder=HERE, sealed=SEALED):
    locked = load(folder / "locked.json")
    if digest({k: v for k, v in locked.items() if k != "digest"}) != locked["digest"]:
        raise SystemExit("The lock changed")
    snaps, scen, attempts = locked["snapshots"], locked["scenarios"], locked["attempts"]
    G_ = load(sealed / "gold.json")
    gold, checker, plans = G_["stories"], load(sealed / "checker.json"), load(folder / "plans.json")["plans"]
    eps, view = {x["episode"]: x for x in load(folder / "episodes.json")}, views_of(folder)
    items = {i["id"]: i for i in load(folder / "items.json")}
    gold = {**{i: dict(x, role="retrospective") for i, x in load("<WORK>/brain015/sealed/natural/gold.json").items()}, **gold}
    items = {**{i["id"]: i for i in load("<WORK>/brain015/run/natural/items.json")}, **items}
    sib = defaultdict(list)
    for x in load(folder / "siblings.json"):
        sib[x["episode"]].append(x["id"])
    rank_ = {"wrong": 0, "mixed": 1, "right": 2}
    grades = {t["id"]: t["grade"] for a in attempts.values() for t in a if t.get("id")}
    memo, sib_rows = {}, []

    def answers(n, rules):
        """All siblings of an episode under a set of learned rules, with the free comparators."""
        k = n, tuple(sorted(rules.items()))
        if k not in memo:
            memo[k] = {}
            for i in sorted(sib[n]):
                e, q, sex = view(i)
                base, new = partial(eps[n]["pair"]), table_of(eps[n]["pair"], {int(j): v for j, v in rules.items()})
                memo[k][i] = study(e, q, sex, base, new)
        return memo[k]

    def siblings(n, rules):
        """{comparator: {case: answer}}; `none` is the state without the lesson."""
        z = answers(n, rules)
        return dict(none={i: x["old"] for i, x in z.items()}, **{c: {i: x["free"][c] for i, x in z.items()} for c in COMPARE})

    def tally(n, a, base):
        c = Counter(move(base[i], a[i], gold[i]["answer"]) for i in a)
        c["net"] = sum(value(a[i], gold[i]["answer"]) for i in a)
        c["exposed right"] = sum(gold[i]["role"] == "exposed" and a[i] == gold[i]["answer"] for i in a)
        return c

    def mix(parts):
        out = Counter()
        for w, c in parts:
            for k, v in c.items():
                out[k] += w * v
        return out

    def said_rule(uid, expected):
        return "YES" if checker[uid] == expected else "NO"

    def said_fact(i, q):
        p, sex = items[i]["people"], [items[i]["genders"][x] for x in items[i]["people"]]
        stated = {(p.index(a), p.index(b), w) for a, w, b in gold[i]["edges"]}
        return "YES" if tuple(q) in stated or inverse(tuple(q), sex) in stated else "NO"

    # Rule probes: once per snapshot, never per index.
    probe_rows, snap_rows = [], []
    for k, s in sorted(snaps.items()):
        if not s["rules"]:
            continue
        n, g = s["episode"], grades[k]
        ans = siblings(n, s["rules"])
        none, kept = {c: tally(n, ans["none"], ans["none"]) for c in COMPARE}, {c: tally(n, ans[c], ans["none"]) for c in COMPARE}
        for b, p in s["probes"].items():
            e = next((x for x in p["eligible"] if x["uid"] == p["pick"]), None)
            r = said_rule(e["uid"], e["expected"]) if e else None
            probe_rows.append(dict(episode=n, twin=eps[n]["twin"], snapshot=k, grade=g, kinds=s["kinds"], bank=b, size=len(p["bank"]), eligible=len(p["eligible"]), pick=p["pick"], expected=e and e["expected"], separates=e and e["separates"], alert=e and e["alert"], reply=r, answer=e and checker[e["uid"]], outcome="stop" if not e else "dispute" if r == "NO" else "match", skipped=[x["uid"] for x in p["eligible"] if x["uid"] != p["pick"]]))
            for name, err in CHECKERS.items():
                q = 0.0 if not e else (1 - err) if r == "NO" else err
                for c in COMPARE:
                    snap_rows.append(dict(episode=n, twin=eps[n]["twin"], snapshot=k, grade=g, kinds=s["kinds"], arm="rule: " + b, checker=name, readout=c, quarantined=q, checks=int(bool(e)), **mix([(1 - q, kept[c]), (q, none[c])])))
        for c in COMPARE:
            snap_rows.append(dict(episode=n, twin=eps[n]["twin"], snapshot=k, grade=g, kinds=s["kinds"], arm="no check", checker="-", readout=c, quarantined=0.0, checks=0, **kept[c]))
            snap_rows.append(dict(episode=n, twin=eps[n]["twin"], snapshot=k, grade=g, kinds=s["kinds"], arm="no lesson", checker="-", readout=c, quarantined=1.0, checks=0, **none[c]))
        for c in COMPARE:
            for i in sorted(ans[c]):
                x = answers(n, s["rules"])[i]
                sib_rows.append(dict(episode=n, snapshot=k, grade=g, case=i, role=gold[i]["role"], length=gold[i]["k"], readout=c, reference=gold[i]["answer"], before=ans["none"][i], after=ans[c][i], move=move(ans["none"][i], ans[c][i], gold[i]["answer"]), kind=x["kind"], old_cost=x["old_cost"], new_cost=x["new_cost"], mirror_warning=x["mirror_warning"]))
    by = {(p["snapshot"], p["bank"]): p for p in probe_rows}

    # Scenarios: one index each. Every arm asks at most one question.
    scen_rows = []
    for key, x in sorted(scen.items()):
        k, i, v = x["snapshot"], x["index"], x["study"]
        n, ref, g = x["episode"], gold[i]["answer"], grades[k]
        plain = settle(v["old"], v["new"])
        fact_reply = said_fact(i, x["fact"]) if x["fact"] else None
        after = settle(*v["fact"]["after_no"]) if x["fact"] else None
        def arm(name, action, bank="joint"):
            p = by[k, bank]
            r = {"FACT": fact_reply, "RULE": p["reply"], "STOP": None}[action]
            for c, err in CHECKERS.items():
                no = 0.0 if r is None else (1 - err) if r == "NO" else err
                changed = after if action == "FACT" else v["old"]
                q = no if action == "RULE" else 0.0
                idx = [(1 - no, plain), (no, changed)]
                kept, none = (tally(n, siblings(n, snaps[k]["rules"])[y], siblings(n, snaps[k]["rules"])["none"]) for y in ("accept", "none"))
                sm = mix([(1 - q, kept), (q, none)])
                scen_rows.append(dict(set=x["set"], episode=n, twin=eps[n]["twin"], snapshot=k, grade=g, kinds=snaps[k]["kinds"], index=i, index_role=gold[i]["role"], index_kind=v["kind"], alert=x["alert"], both_options=bool(x["fact"]) and bool(by[k, "joint"]["pick"]), arm=name, action=action, checker=c, reply=r, disposition=disposition(action, r), checks=int(action != "STOP"),
                                      reference=ref, before=v["old"], unchecked=plain, after_no=changed if action != "STOP" else None, index_net=sum(w * value(a, ref) for w, a in idx), index_right=sum(w * (a == ref) for w, a in idx), index_wrong=sum(w * (a not in (None, ref)) for w, a in idx), sibling_net=sm["net"], joint_net=sum(w * value(a, ref) for w, a in idx) + sm["net"]))
        rule = by[k, "joint"]["pick"]
        arm("no check", "STOP"); arm("fact only", "FACT" if x["fact"] else "STOP"); arm("rule only", "RULE" if rule else "STOP"); arm("route", x["route"]); arm("rule first", x["rule_first"])
        arm("route, bank of 3", x["route3"], "joint3"); arm("rule only, bank of 3", "RULE" if by[k, "joint3"]["pick"] else "STOP", "joint3")
    # Free comparators on the index.
    free_rows = [dict(set=x["set"], episode=x["episode"], twin=eps[x["episode"]]["twin"], snapshot=x["snapshot"], grade=grades[x["snapshot"]], index=x["index"], index_kind=x["study"]["kind"], reference=gold[x["index"]]["answer"], old=x["study"]["old"], new=x["study"]["new"], old_cost=x["study"]["old_cost"], new_cost=x["study"]["new_cost"], **{c: grade(x["study"]["free"][c], gold[x["index"]]["answer"]) for c in COMPARE}, mirror=x["study"]["mirror"], mirror_warning=x["study"]["mirror_warning"]) for x in scen.values()]

    # Learning controls on clean receipts: what each question of the menu would have brought.
    learn = {}
    for n, p in plans.items():
        gain = {}
        for t in attempts[n]:
            if t["kind"] in ("clean, fixed menu", "clean") and t["receipts"] and len(t["receipts"]) > 1:
                a = siblings(n, t["rules"]) if t["rules"] else None
                gain[t["receipts"][1][0]] = (tally(n, a["accept"], a["none"])["net"] - tally(n, a["none"], a["none"])["net"]) if a else 0
        pos = [u for u in p["menu"] if p["warm"]["forecast"]["scores"].get(u, {}).get("forecast", 0) > 0]
        learn[n] = dict(gain=[gain.get(u) for u in p["menu"]], pick={a: p["menu"].index(p["warm"][a]["pick"]) if p["warm"][a]["pick"] else None for a in ("trace", "forecast", "split", "R")}, positive_forecast=[p["menu"].index(u) for u in pos], positive_forecast_mean=sum(gain[u] for u in pos) / len(pos) if pos else 0, uniform_mean=sum(gain[u] for u in p["menu"]) / 4)
    save(folder / "scores.json", dict(probes=probe_rows, snapshots=snap_rows, scenarios=scen_rows, free=free_rows, learning=learn))
    with open(folder / "siblings.jsonl", "w", encoding="utf-8", newline="\n") as h:
        h.writelines(json.dumps(r) + "\n" for r in sib_rows)
    m = metrics(folder, locked, probe_rows, snap_rows, scen_rows, free_rows, learn, sib_rows, eps)
    m["fixture_direct_support"] = fixture()
    save(folder / "metrics.json", m)
    print("scored", len(scen_rows), len(sib_rows))
    return m


def level(rows, f):
    """Mean over snapshots within an episode, then over the episodes of a twin pair. {twin: value}"""
    e = defaultdict(lambda: defaultdict(list))
    for r in rows:
        e[r["twin"]][r["episode"], r["snapshot"]].append(f(r))
    out = {}
    for t, s in e.items():
        per = defaultdict(list)
        for (n, _), v in s.items():
            per[n].append(sum(v) / len(v))
        out[t] = sum(sum(v) / len(v) for v in per.values()) / len(per)
    return {t: round(v, 4) for t, v in sorted(out.items())}


def metrics(folder, locked, probes, snaps, scen, free, learn, sib_rows, eps):
    past, scen = [r for r in scen if r["set"] == "retrospective"], [r for r in scen if r["set"] == "fresh"]
    past_free, free = [r for r in free if r["set"] == "retrospective"], [r for r in free if r["set"] == "fresh"]
    stress = lambda r: "both, adaptive" in r["kinds"] and r["grade"] in ("wrong", "mixed")
    anywrong = lambda r: r["grade"] in ("wrong", "mixed")
    clean = lambda r: "clean" in r["kinds"]
    groups = dict(stress=stress, all_wrong=anywrong, clean=clean, right=lambda r: r["grade"] == "right")
    m = dict(attempts={k: dict(Counter(t["grade"] if t.get("grade") else t["note"] for a in locked["attempts"].values() for t in a if t["kind"] == k)) for k in sorted({t["kind"] for a in locked["attempts"].values() for t in a})})
    pick = lambda rows, g, **kw: [r for r in rows if groups[g](r) and all(r[k] == v for k, v in kw.items())]
    def contrast(a, b, g, c, f):
        A, B = (level(pick(scen, g, arm=x, checker=c), lambda r: r[f]) for x in (a, b))
        d = {t: round(A[t] - B[t], 4) for t in A}
        return dict(by_twin=d, mean=round(sum(d.values()) / len(d), 4) if d else None, positive=sum(v > 1e-9 for v in d.values()), negative=sum(v < -1e-9 for v in d.values()))
    m["primary"] = {f"{a} - {b}, {f}, {g}, {c}": contrast(a, b, g, c, f) for a, b in (("route", "no check"), ("route", "rule only"), ("route", "fact only"), ("route", "rule first"), ("rule only", "no check"), ("route, bank of 3", "no check")) for f in ("sibling_net", "index_net", "joint_net") for g in ("stress", "clean") for c in CHECKERS}
    def arms(g):
        out = {}
        for a in sorted({r["arm"] for r in snaps}):
            for c in ("right", "five", "flipped", "-"):
                r = [x for x in snaps if groups[g](x) and x["arm"] == a and x["checker"] == c and x["readout"] == "accept"]
                if r:
                    out[a + ", " + c] = dict(snapshots=len(r), checks=sum(x["checks"] for x in r), quarantined=round(sum(x["quarantined"] for x in r), 2), **{k: round(sum(x.get(k, 0) for x in r), 2) for k in ("net", *MOVES, "exposed right")}, net_by_twin=level(r, lambda x: x.get("net", 0)))
        return out
    m["arms_stress"], m["arms_clean"], m["arms_all_wrong"], m["arms_right"] = arms("stress"), arms("clean"), arms("all_wrong"), arms("right")
    m["banks"] = {g: {b: dict(Counter(p["outcome"] for p in probes if groups[g](p) and p["bank"] == b), reads=sum(p["size"] for p in probes if groups[g](p) and p["bank"] == b), eligible=sum(p["eligible"] for p in probes if groups[g](p) and p["bank"] == b), coverage_by_twin=level([p for p in probes if groups[g](p) and p["bank"] == b], lambda p: p["pick"] is not None)) for b in sorted({p["bank"] for p in probes})} for g in groups}
    m["order_changes_the_probe"] = {b: sum(p["pick"] != q["pick"] for p in probes if p["bank"] == "joint" for q in probes if q["bank"] == b and q["snapshot"] == p["snapshot"]) for b in ("joint, hash order", "joint, clean reading first")}
    I = {}
    for g in groups:
        for a in sorted({r["arm"] for r in scen}):
            for c in CHECKERS:
                r = pick(scen, g, arm=a, checker=c)
                I[f"{g} | {a} | {c}"] = dict(scenarios=len(r), checks=sum(x["checks"] for x in r), actions=dict(Counter(x["action"] for x in r)), index_right=round(sum(x["index_right"] for x in r), 2), index_wrong=round(sum(x["index_wrong"] for x in r), 2), sibling_net=round(sum(x["sibling_net"] for x in r), 2), joint_net=round(sum(x["joint_net"] for x in r), 2))
    m["index"] = {k: v for k, v in I.items()}
    m["alert_cell"] = {g: {a: dict(n=len(r), indexes=len({x["index"] for x in r}), twins=len({x["twin"] for x in r}), index_right=round(sum(x["index_right"] for x in r), 2), index_wrong=round(sum(x["index_wrong"] for x in r), 2), joint_net=round(sum(x["joint_net"] for x in r), 2)) for a in ("no check", "fact only", "rule only", "route", "rule first") for r in [[x for x in pick(scen, g, arm=a, checker="right") if x["alert"] and x["both_options"]]]} for g in ("all_wrong", "right")}
    m["both_options_available"] = {g: {a: dict(n=len(r), index_net=round(sum(x["index_net"] for x in r), 2), sibling_net=round(sum(x["sibling_net"] for x in r), 2), joint_net=round(sum(x["joint_net"] for x in r), 2)) for a in ("no check", "fact only", "rule only", "route", "rule first") for r in [[x for x in pick(scen, g, arm=a, checker="right") if x["both_options"]]]} for g in ("all_wrong", "right")}
    m["index_kinds"] = {g: dict(Counter(r["index_kind"] for r in free if g_(r))) for g, g_ in (("wrong", anywrong), ("right", groups["right"]))}
    m["free_on_index_clashes"] = {g: dict(n=len(r), **{c: dict(Counter(x[c] for x in r)) for c in COMPARE}) for g, g_ in (("wrong", anywrong), ("right", groups["right"])) for r in [[x for x in free if g_(x) and x["index_kind"] == "clash"]]}
    m["mirror_warnings"] = dict(Counter(r["grade"] + ": new " + grade(r["new"], r["reference"]) + ", rival " + grade(r["mirror_warning"], r["reference"]) for r in free if r["mirror_warning"]))
    m["free_siblings"] = {g: {c: {k: round(sum(x.get(k, 0) for x in r), 2) for k in ("net", *MOVES)} for c in COMPARE for r in [[x for x in snaps if groups[g](x) and x["arm"] == "no check" and x["readout"] == c]]} for g in groups}
    m["rule_check_after_keep"] = {g: {a: round(sum(x["net"] for x in snaps if groups[g](x) and x["arm"] == a and x["readout"] == "keep" and x["checker"] in ("right", "-")), 2) for a in ("no lesson", "no check", "rule: joint", "rule: joint3")} for g in groups}
    def cell(rows, g, need):
        return {a: dict(n=len(r), indexes=len({x["index"] for x in r}), twins=len({x["twin"] for x in r}), actions=dict(Counter(x["action"] for x in r)), index_right=round(sum(x["index_right"] for x in r), 2), index_wrong=round(sum(x["index_wrong"] for x in r), 2), sibling_net=round(sum(x["sibling_net"] for x in r), 2), joint_net=round(sum(x["joint_net"] for x in r), 2), index_net_by_twin=level(r, lambda x: x["index_net"]), joint_net_by_twin=level(r, lambda x: x["joint_net"])) for a in ("no check", "fact only", "rule only", "route", "rule first") for r in [[x for x in rows if groups[g](x) and x["arm"] == a and x["checker"] == "right" and need(x)]]}
    m["retrospective_indexes"] = {name: {g: cell(past, g, need) for g in ("stress", "clean")} for name, need in (("alert and both options", lambda x: x["alert"] and x["both_options"]), ("both options, no alert", lambda x: x["both_options"] and not x["alert"]), ("all changed answers", lambda x: True))}
    m["retrospective_clashes_free"] = {g: dict(n=len(r), stories=len({x["index"] for x in r}), **{c: dict(Counter(x[c] for x in r)) for c in COMPARE}) for g in ("stress", "clean") for r in [[x for x in past_free if {"stress": x["grade"] in ("wrong", "mixed"), "clean": x["grade"] == "right"}[g] and x["index_kind"] == "clash"]]}
    m["retrospective_mirror_warnings"] = dict(Counter(r["grade"] + ": new " + grade(r["new"], r["reference"]) + ", rival " + grade(r["mirror_warning"], r["reference"]) for r in past_free if r["mirror_warning"]))
    m["learning"] = learn
    m["realised_exposed_right_before"] = {n: sum(r["before"] == r["reference"] for r in {(x["case"]): x for x in sib_rows if x["episode"] == n and x["role"] == "exposed"}.values()) for n in eps}
    o = load(folder / "outcome.json") if (folder / "outcome.json").exists() else None
    if o:
        wrongb = [b for b in o["ask"] if b.endswith("wrong")]
        L = [b for b in o["ask"] if o["gate"][b]["rules"]]
        m["store"] = dict(branches=len(o["ask"]), with_rules=len(L), wrong=len(wrongb), teacher_attempts=max(x["teacher_attempts"] for k in o if k.startswith("ask") for x in o[k].values()), quarantine_undoes_all=all(x["after"] == x["before"] for x in o["ask_quarantined"].values()), restored_same=all(o["ask_restored"][b]["after"] == x["after"] for b, x in o["ask"].items()),
                          admitted_again_by_a_new_gate_pass=sum(o["gate_after_quarantine"][b]["rules"] == o["gate"][b]["rules"] for b in L), withdrawn_leaves_no_rule=sum(not o["gate_withdrawn"][b]["rules"] for b in L), late_copies_refused=sum(r == ["withdrawn", "revoked", "revoked", "unresolved"] for r in o["replay"].values() if r), replays=sum(bool(r) for r in o["replay"].values()), same_after_replay=sum(o["gate_replayed"][b]["rules"] == o["gate_withdrawn"][b]["rules"] for b in o["ask"]), clean_rebuild=sum(x["same"] for x in o["rebuild"].values()), other_scope_changes_answers=sum(x["other_scope"] != x["before"] for x in o["ask"].values()), memory_agrees=agree(o, sib_rows))
        # A NO kept as an eliminating receipt: no surviving completion can carry the bundle, so a later gate pass admits nothing.
    m["negative_receipt"] = negative(folder, locked, probes)
    return m


def agree(o, sib_rows):
    """Store answers after restart against the in-memory rows, case by case."""
    mem = {(r["snapshot"], r["case"]): r["after"] for r in sib_rows if r["readout"] == "accept"}
    got = [(o["ask"][b]["after"][i]["answer"], mem[k, i]) for b, k in o["snapshots"].items() for i in o["ask"][b]["after"] if (k, i) in mem]
    return [sum(a == b for a, b in got), len(got)]


def negative(folder, locked, probes):
    plans, eps, c = load(folder / "plans.json")["plans"], {x["episode"]: x for x in load(folder / "episodes.json")}, Counter()
    fc = {u: [f[0] for f in fs] for p in plans.values() for u, fs in p["forecasts"].items()}
    for p in probes:
        if p["bank"] == "joint" and p["reply"] == "NO":
            alive = [i for i in locked["snapshots"][p["snapshot"]]["alive"] if fc[p["pick"]][i] != p["expected"]]
            c["no completion left, nothing admitted" if not alive else "completions left"] += 1
    return dict(c)
