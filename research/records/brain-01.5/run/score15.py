"""Evaluator of the transfer panel. Decisions first, reference afterwards. python -B score15.py"""
from common15 import *
from collections import Counter
sys.path.append("<WORK>/brain014/run")
from plan15 import donors, strict


def plain(domains, forecasts, receipts):
    """The plain table: the same elimination and two-source rule in a few lines of its own."""
    worlds = list(product(*domains))
    alive = [i for i in range(len(worlds)) if all(forecasts[u][i][0] in (None, a) for u, a in receipts)]
    rules = {}
    for j in range(len(domains)):
        values = {worlds[i][j] for i in alive}
        near = lambda i: [k for k, w in enumerate(worlds) if w[j] != worlds[i][j] and w[1 - j] == worlds[i][1 - j]]
        informs = lambda u, a: all(forecasts[u][i][0] == a and j in forecasts[u][i][1] and any(forecasts[u][k][0] not in (None, a) for k in near(i)) for i in alive)
        if len(values) == 1 and sum(informs(u, a) for u, a in receipts) >= 2:
            rules[j] = values.pop()
    return rules


def three(before, after):
    """Keep the old answer, accept the new one, or give no answer while two answers compete. An open question that gets an answer is no clash."""
    x, y = before["answer"], after["answer"]
    return dict(keep=x if x is not None else y, accept=y, defer=x if x == y else y if x is None else None)


def lock(folder):
    """Every alternative of every target, written before the reference is opened."""
    out = load(folder / "outcome.json")
    rows = {b: {i: dict(before=a["before"][i], after=a["after"][i], decisions=three(a["before"][i], a["after"][i])) for i in a["after"]} for b, a in out["ask"].items()}
    save(folder / "decisions.json", dict(rows=rows, digest=digest(rows)))


def main(folder=HERE, sealed=SEALED):
    plans, out, states = load(folder / "plans.json"), load(folder / "outcome.json"), load(folder / "states.json")
    lock(folder)
    dec = load(folder / "decisions.json")
    if digest(plans["plans"]) != plans["digest"] or digest(states["states"]) != states["digest"] or digest(dec["rows"]) != dec["digest"]:
        raise SystemExit("Something changed after the lock")
    plans, jobs, asks, eps = plans["plans"], load(folder / "jobs.json"), load(folder / "asks.json"), {x["episode"]: x for x in load(folder / "episodes.json")}
    gold, checker, seen = load(sealed / "gold.json"), load(sealed / "checker.json"), donors(folder)
    truth = {x["episode"]: x for x in gold["episodes"]}
    rows, table, memo = [], [], {}

    def answers(n, rules):
        k = n, tuple(sorted(rules.items()))
        if k not in memo:
            memo[k] = {i: {f: z[f] for f in ("answer", "status")} for i, x in asks[n]["targets"].items() for z in [solve([tuple(e) for e in x["edges"]], x["query"], table_of(eps[n]["pair"], rules))]}
        return memo[k]

    def put(n, arm, condition, before, after, weight=1.0, calls=0, **more):
        ref = {i: gold["stories"][i]["answer"] for i in after}
        b, a = ({i: x["answer"] if isinstance(x, dict) else x for i, x in z.items()} for z in (before, after))
        st = lambda z, i: z[i]["status"] if isinstance(z[i], dict) else None
        rows.extend(dict(episode=n, arm=arm, condition=condition, case=i, role=gold["stories"][i]["role"], reference=ref[i], before=b[i], after=a[i], before_status=st(before, i), after_status=st(after, i), weight=weight, target_teacher_attempts=calls) for i in sorted(ref))
        c = Counter()
        for i, y in ref.items():
            x, z = b[i], a[i]
            if y is None:
                c["unsupported_new"] += x is None and z is not None
                continue
            c["open_to_right"] += x is None and z == y
            c["open_to_wrong"] += x is None and z not in (None, y)
            c["wrong_to_right"] += x not in (None, y) and z == y
            c["right_to_wrong"] += x == y and z not in (None, y)
            c["right_to_open"] += x == y and z is None
            c["wrong_to_open"] += x not in (None, y) and z is None
            c["right_after"] += z == y; c["wrong_after"] += z not in (None, y); c["open_after"] += z is None
            c["clash"] += x is not None and z is not None and x != z
        c["net"] = c["open_to_right"] + c["wrong_to_right"] - c["right_to_wrong"] - c["right_to_open"]
        c["new_wrong"] = c["open_to_wrong"] + c["right_to_wrong"]
        table.append(dict(episode=n, arm=arm, condition=condition, weight=weight, **c, **more))

    for n, p in sorted(plans.items()):
        pair, dom = eps[n]["pair"], eps[n]["domains"]
        none, right = out["ask"][n + ".none"], dict(enumerate(truth[n]["truth"]))
        base = none["after"]
        if base != answers(n, {}) or none["rules"]:
            raise SystemExit("The empty state is not the partial table")
        put(n, "all rules known", "accept", base, answers(n, right))
        brain = Bridge(dom, [seen[n]["rows"][u]["donor"] for u in (p["prior"], *p["menu"])])
        U = strict(brain)
        for b in [n + ".none", *(f"{n}.q{m}" for m in range(4))]:
            arm, a, r = b.split(".")[1], out["ask"][b], [tuple(x) for x in jobs[b]["receipts"]]
            mem = brain.state(r)["rules"]
            stored = {j: v for j, s in enumerate(pair) if (v := states["states"][b]["rules"].get("+".join(SLOTS[s][0])))}
            if stored != mem or a["after"] != answers(n, stored) or a["before"] != base:
                raise SystemExit("Store and memory disagree: " + b)
            before_unique = brain.state(r[:1])["unique"]
            info = dict(rules={j: dict(value_right=v == right[j], kind="confirmed only" if j in before_unique else "newly settled") for j, v in stored.items()}, plain_table_same=plain(dom, p["forecasts"], r) == stored)
            for how in ("keep", "accept", "defer"):
                put(n, arm, how, base, {i: x["decisions"][how] for i, x in dec["rows"][b].items()}, calls=a["teacher_attempts"], **info)
            for name, z in (("rules removed", out["ask_removed"][b]["after"]), ("restored", out["ask_restored"][b]["after"]), ("other scope", a["other_scope"]), ("source withdrawn", out["ask_withdrawn"][b]["after"])):
                put(n, arm, name, base, z)
            put(n, arm, "gate U", base, answers(n, U.state(r)["rules"]), simulated=True)
            if len(r) > 1:
                c = brain.state(r[1:])
                put(n, arm, "cold", base, answers(n, brain.sandbox_only(c)), simulated=True)
        copy = {(t["arm"], t["condition"]): t for t in table if t["episode"] == n}
        for arm in ("trace", "forecast", "split"):
            for regime in ("warm", "cold"):
                v = p[regime][arm]
                src = f"q{p['menu'].index(v['pick'])}" if v["pick"] else "none"
                for cond in (("keep", "accept", "defer", "rules removed", "restored", "other scope", "source withdrawn", "gate U") if regime == "warm" else ("cold",)):
                    t = copy.get((src, cond)) or copy["none", "accept"]
                    after = {r["case"]: dict(answer=r["after"], status=r["after_status"]) for r in rows if (r["episode"], r["arm"], r["condition"]) == (n, src, t["condition"])}
                    put(n, arm, cond, base, after, picked=v["pick"], branch=src, rules=t.get("rules", {}))
    save(folder / "scores.json", table)
    with open(folder / "scores.jsonl", "w", encoding="utf-8", newline="\n") as h:
        h.writelines(json.dumps(r) + "\n" for r in rows)
    m = metrics(table, plans, out, truth, jobs)
    save(folder / "metrics.json", m)
    return m


def metrics(table, plans, out, truth, jobs):
    F = ("net", "open_to_right", "wrong_to_right", "right_to_wrong", "right_to_open", "open_to_wrong", "wrong_to_open", "new_wrong", "unsupported_new", "clash", "right_after", "wrong_after", "open_after")
    at, eps, zero = {(t["episode"], t["arm"], t["condition"]): t for t in table}, sorted(plans), Counter()
    total = lambda arm, cond: {f: sum(at.get((n, arm, cond), zero)[f] if (n, arm, cond) in at else 0 for n in eps) for f in F}
    m = dict(arms={a: {c: total(a, c) for c in ("keep", "accept", "defer", "rules removed", "restored", "other scope", "source withdrawn", "gate U", "cold")} for a in ("trace", "forecast", "split")}, none=total("none", "accept"), ceiling=total("all rules known", "accept"))
    get = lambda n, q, c, f: at[n, f"q{q}", c][f]
    m["uniform"] = {c: {f: sum(get(n, q, c, f) for n in eps for q in range(4)) / 4 for f in F} for c in ("keep", "accept", "defer", "gate U", "cold")}
    m["best_single_question"] = sum(max(0, *(get(n, q, "accept", "net") for q in range(4))) for n in eps)
    def tied(n):
        s = {u: v["score"] for u, v in plans[n]["warm"]["split"]["scores"].items()}
        top = max(s.values(), default=0)
        return [plans[n]["menu"].index(u) for u, v in s.items() if v == top] if top > 0 else []
    ties = {n: tied(n) for n in eps}
    m["split_over_ties"] = dict(tied={n: len(t) for n, t in ties.items()}, **{k: sum(f([get(n, q, "accept", "net") for q in t]) if t else 0 for n, t in ties.items()) for k, f in (("mean", lambda v: sum(v) / len(v)), ("lowest", min), ("highest", max))}, mean_new_wrong=sum(sum(get(n, q, "accept", "new_wrong") for q in t) / len(t) if t else 0 for n, t in ties.items()))
    pick = lambda n, a: plans[n]["warm"][a]["pick"]
    m["episodes"] = {n: dict(stratum=truth[n]["stratum"], menu=[get(n, q, "accept", "net") for q in range(4)], choices={a: plans[n]["menu"].index(pick(n, a)) if pick(n, a) else None for a in ("trace", "forecast", "split", "R")}, trace_net=at[n, "trace", "accept"]["net"], trace_rules=at[n, "trace", "accept"]["rules"],
                             ceiling=at[n, "all rules known", "accept"]["net"], menu_can_earn=list(truth[n]["admitting_on_true_links"].values())) for n in eps}
    m["selection"] = dict(scheduled=8, built=len(eps), questions={a: sum(bool(pick(n, a)) for n in eps) for a in ("trace", "forecast", "split")}, stops={a: sum(not pick(n, a) for n in eps) for a in ("trace", "forecast", "split")}, prior_receipts=len(eps), trace_differs_from_forecast=sum(pick(n, "trace") != pick(n, "forecast") for n in eps), R_differs_from_trace=sum(pick(n, "R") != pick(n, "trace") for n in eps))
    kinds = Counter(r["kind"] + (", right" if r["value_right"] else ", WRONG") for n in eps for r in at[n, "trace", "accept"]["rules"].values())
    m["trace_rules"] = dict(kinds)
    m["trace_gains_by_rule_kind"] = {k: sum(at[n, "trace", "accept"]["open_to_right"] + at[n, "trace", "accept"]["wrong_to_right"] for n in eps if any(r["kind"] == k for r in at[n, "trace", "accept"]["rules"].values())) for k in ("newly settled", "confirmed only")}
    m["plain_table_same_rules"] = [sum(at[n, f"q{q}", "accept"]["plain_table_same"] for n in eps for q in range(4)), 4 * len(eps)]
    # Store lifecycle over all branches with a source to withdraw.
    W = {b: x for b, x in out["withdraw"].items() if x}
    m["lifecycle"] = dict(branches=len(W), rules_before=sum(x["rules_before"] for x in W.values()), rules_after_withdrawal=sum(x["rules_after"] for x in W.values()), branches_with_a_rule=sum(x["rules_before"] > 0 for x in W.values()),
        rules_with_other_support_after_gate=sum(len(out["gate_withdrawn"][b]["rules"]) for b in W), rules_after_replay_same=sum(out["gate_replayed"][b]["rules"] == out["gate_withdrawn"][b]["rules"] and out["gate_replayed"][b]["origins"] == out["gate_withdrawn"][b]["origins"] for b in W), copies_stored=sum(x["copies"] == ["imported", "imported"] for x in W.values()),
        replies_to_replay={"|".join(x): c for x, c in Counter(tuple(x) for x in out["replay"].values() if x).items()}, same_as_clean_rebuild=[sum(x["same"] for x in out["rebuild"].values()), len(out["rebuild"])], rebuild_with_rules_left=sum(x["rules"] > 0 for x in out["rebuild"].values()), notes_left=sum(x["notes_left"] for x in W.values()), notes_written=sum(out["record"].values()),
        other_scope_rule_kept=sum(x["other_rule_kept"] for x in W.values()), same_origin_live_in_other_scope=sum(x["same_origin_live_in_other_scope"] for x in W.values()), unrelated_rule_kept=sum(out[s][b]["unrelated"] for s in ("gate", "gate_withdrawn", "gate_replayed") for b in out["gate"]), unrelated_of=3 * len(out["gate"]),
        stale_rules_served=sum(out["stale"].values()), served_before_gate=sum(len(x["rules"]) for b, x in out["ask_withdrawn_before_gate"].items() if b in W), other_scope_changes_answers=sum(x["other_scope"] != x["before"] for x in out["ask"].values()), scope_branches=len(out["ask"]),
        removal_undoes_all=all(x["after"] == x["before"] for x in out["ask_removed"].values()), restored_same=all(out["ask_restored"][b]["after"] == x["after"] for b, x in out["ask"].items()))
    m["target_teacher_attempts"] = max(x["teacher_attempts"] for k in out if k.startswith("ask") for x in out[k].values())
    return m


if __name__ == "__main__":
    with ledger("score the transfer panel"):
        m = main()
    print(json.dumps(m))
