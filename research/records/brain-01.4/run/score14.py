"""Evaluator. Opens the reference only after plans, replies and states are locked. python -B score14.py"""
from common14 import *
from collections import Counter, defaultdict
from plan14 import donors, strict

ARMS = ("trace", "admission", "forecast", "split", "risk_trace", "path", "R", "H")


def plain(domains, forecasts, receipts):
    """The plain table: the same elimination and two-source rule in a few lines of its own, without the kit."""
    worlds = list(product(*domains))
    alive = [i for i in range(len(worlds)) if all(forecasts[u][i][0] in (None, a) for u, a in receipts)]
    rules = {}
    for j in range(len(domains)):
        values = {worlds[i][j] for i in alive}
        if len(values) != 1:
            continue
        def informs(u, a):
            for i in alive:
                near = [k for k, w in enumerate(worlds) if w[j] != worlds[i][j] and w[1 - j] == worlds[i][1 - j]]
                if forecasts[u][i][0] != a or j not in forecasts[u][i][1] or all(forecasts[u][k][0] in (None, a) for k in near):
                    return False
            return True
        if sum(informs(u, a) for u, a in receipts) >= 2:
            rules[j] = values.pop()
    return rules


def main(folder=HERE, sealed=SEALED):
    plans, out = load(folder / "plans.json"), load(folder / "outcome.json")
    states, jobs = load(folder / "states.json"), load(folder / "jobs.json")
    if digest(plans["plans"]) != plans["digest"] or digest(states["states"]) != states["digest"] or out["plan_digest"] != plans["digest"]:
        raise SystemExit("Something changed after the lock")
    plans, notes, asks = plans["plans"], load(folder / "replies.json"), load(folder / "asks.json")
    gold, eps = load(sealed / "gold.json"), {x["episode"]: x for x in load(folder / "episodes.json")}
    truth, checker = {x["episode"]: x for x in gold["episodes"]}, load(sealed / "checker.json")
    ref = {n: {i: gold["stories"][i]["answer"] for i in a["targets"]} for n, a in asks.items()}
    seen = donors(folder)
    rows, table, support, memo = [], [], [], {}

    def answers(n, rules):
        k = n, tuple(sorted(rules.items()))
        if k not in memo:
            t = table_of(eps[n]["pair"], rules)
            memo[k] = {i: solve([tuple(e) for e in x["edges"]], x["query"], t)["answer"] for i, x in asks[n]["targets"].items()}
        return memo[k]

    def put(n, arm, condition, before, after, calls=0, **more):
        rows.extend(dict(episode=n, arm=arm, condition=condition, case=i, reference=ref[n][i], before=before[i], after=after[i], target_teacher_attempts=calls, role=gold["stories"][i]["role"]) for i in sorted(ref[n]))
        t = transitions(ref[n], before, after)
        table.append(dict(episode=n, arm=arm, condition=condition, gains=t["gains"], losses=t["losses"], net=t["net"], new_wrong=t["new_wrong"], unsupported_new=t["unsupported"].get("new_accepts", 0), supported=t["supported"], **more))
        return table[-1]

    for n, p in sorted(plans.items()):
        pair, dom, first = eps[n]["pair"], eps[n]["domains"], [p["prior"], checker[p["prior"]]]
        base = out["ask"][n + ".none"]["after"]
        if base != answers(n, {}):
            raise SystemExit("The store's empty state is not the partial table")
        right = dict(enumerate(truth[n]["truth"]))
        full = answers(n, right)
        put(n, "full rules", "ceiling", base, full)
        prior_unique = p["prior_state"]["unique"]
        brain = Bridge(dom, [seen[n]["rows"][u]["donor"] for u in (p["prior"], *p["menu"])])
        U = strict(brain)

        def kinds(state_rules, cold=False):
            """What the second answer did for every accepted rule."""
            return {j: dict(value_right=v == right[int(j)], kind="one source, disposable" if cold else "confirmed only" if str(j) in {str(x) for x in prior_unique} else "newly settled") for j, v in state_rules.items()}

        def by_slot(asked):
            """Clean gains that vanish when only this rule is taken away."""
            g = [i for i in ref[n] if ref[n][i] and base[i] != ref[n][i] and asked["after"][i] == ref[n][i]]
            return {j: sum(asked["without"][j][i] != ref[n][i] for i in g) for j in ("0", "1")}
        branch = {}
        for m, u in [(None, None), *enumerate(p["menu"])]:
            for x in ("", "x"):
                name = f"{n}.q{m}{x}" if u else n + ".none"
                if name not in out["ask"] or not u and x:
                    continue
                a, kept = out["ask"][name], out["admit"][name]
                receipts = jobs[name]["receipts"]
                st = brain.state([tuple(r) for r in receipts])
                stored = {j: kept["rules"].get("+".join(SLOTS[pair[j]][0])) for j in (0, 1)}
                stored = {j: v for j, v in stored.items() if v}
                if stored != st["rules"] or a["after"] != answers(n, stored):
                    raise SystemExit("Store and memory disagree: " + name)
                small = plain(dom, p["forecasts"], receipts)
                arm = "none" if not u else f"q{m}"
                cond = "warm-corrupt" if x else "warm-clean"
                b = put(n, arm, cond, base, a["after"], a["teacher_attempts"], donor=u, rules=kinds(stored), conflict=st["conflict"], gains_by_slot=by_slot(a), plain_table_same=small == st["rules"],
                        reply_kind=notes[f"{n}.q{m}"]["corrupt_kind"] if x else None)
                put(n, arm, cond + "/plain table", base, answers(n, small))
                put(n, arm, cond + "/rules removed on a copy", base, out["ask_removed"][name]["after"], out["ask_removed"][name]["teacher_attempts"])
                put(n, arm, cond + "/restored", base, out["ask_restored"][name]["after"], out["ask_restored"][name]["teacher_attempts"])
                put(n, arm, cond + "/wrong scope", base, a["wrong_scope"], a["teacher_attempts"])
                put(n, arm, cond + "/withdrawn", base, out["ask_withdrawn"][name]["after"], out["ask_withdrawn"][name]["teacher_attempts"])
                put(n, arm, cond + "/exact-answer cache", base, base)                                    # no target question was ever asked before
                su = U.state([tuple(r) for r in receipts])
                put(n, arm, cond + "/gate U", base, answers(n, su["rules"]), rules=kinds(su["rules"]), conflict=su["conflict"], simulated=True)
                if u:
                    c = brain.state([tuple(receipts[-1])])
                    got = brain.sandbox_only(c)
                    put(n, arm, cond.replace("warm", "cold"), base, answers(n, got), rules=kinds(got, True), conflict=c["conflict"], simulated=True)
                branch[arm + x] = b
                support.append(dict(episode=n, branch=arm + x, receipts=[dict(donor=r[0], root="family-" + r[0], reply=r[1]) for r in receipts], alive_before=p["prior_state"]["alive"], alive_after=list(st["alive"]), conflict=st["conflict"], unique=st["unique"], support_roots=st["support"], rules=st["rules"],
                                    kinds=kinds(stored), gate_U=dict(alive=list(su["alive"]), rules=su["rules"], conflict=su["conflict"]),
                                    restart_same=out["reopen"][name] == kept, duplicate=[out["duplicate"][name], out["admit_duplicate"][name]["refused_duplicates"], out["admit_duplicate"][name]["rules"] == kept["rules"]],
                                    withdrawn_equals_prior_state=out["admit_withdrawn"][name]["rules"] == out["admit"][n + ".none"]["rules"], replay=out["replay"][name], replay_changes_nothing=out["admit_replayed"][name] == out["admit_withdrawn"][name],
                                    unrelated_rule_kept=all(out[s][name]["unrelated"] for s in ("admit", "admit_duplicate", "admit_withdrawn", "admit_replayed")), wrong_scope_same_as_no_rule=a["wrong_scope"] == base))
        find = {(t["arm"], t["condition"]): t for t in table if t["episode"] == n}
        for regime in ("warm", "cold"):
            for arm in ARMS + (("HU",) if regime == "warm" else ()):
                u = p[regime][arm]["pick"]
                src = "none" if u is None else f"q{p['menu'].index(u)}"
                for how in ("clean", "corrupt"):
                    cond = f"{regime}-{how}" + ("/gate U" if arm == "HU" else "")
                    t = find.get((src, cond)) or (find.get((src, "warm-clean")) if src == "none" else None)
                    if t is None:
                        continue
                    if arm == "HU" and src == "none":
                        t = find["none", "warm-clean/gate U"]
                    picked = {r["case"]: r["after"] for r in rows if (r["episode"], r["arm"], r["condition"]) == (n, src, t["condition"])}
                    put(n, arm, f"{regime}-{how}", base, picked, pick=u, source=[src, t["condition"]], rules=t.get("rules", {}), gains_by_slot=t.get("gains_by_slot"), conflict=t.get("conflict"))
    save(folder / "scores.json", dict(table=table, support=support))
    with open(folder / "scores.jsonl", "w", encoding="utf-8", newline="\n") as h:
        h.writelines(json.dumps(r) + "\n" for r in rows)
    m = metrics(table, support, plans, truth, asks, gold, answers, ref)
    save(folder / "metrics.json", m)
    return m


def metrics(table, support, plans, truth, asks, gold, answers, ref):
    at = {(t["episode"], t["arm"], t["condition"]): t for t in table}
    eps, zero = sorted(plans), dict(net=0, new_wrong=0, unsupported_new=0, gains=0, losses=0, rules={})
    def total(arm, cond, field="net"):
        return sum(at.get((n, arm, cond), zero)[field] for n in eps)
    menu = lambda n, cond: [at.get((n, f"q{m}", cond), zero)["net"] for m in range(4)]
    fields = ("net", "gains", "losses", "new_wrong", "unsupported_new")
    out = dict(episodes={}, arms={}, comparisons={}, uniform={}, best={})
    for cond in ("warm-clean", "cold-clean", "warm-corrupt", "cold-corrupt"):
        out["arms"][cond] = {a: {f: total(a, cond, f) for f in fields} for a in ("none",) * cond.startswith("warm") + ARMS + ("HU",) * cond.startswith("warm")}
        out["uniform"][cond] = {f: sum(sum(at.get((n, f"q{m}", cond), zero)[f] for m in range(4)) / 4 for n in eps) for f in fields}
        out["best"][cond] = sum(max([0, *menu(n, cond)]) for n in eps)
    out["ceiling"] = total("full rules", "ceiling")
    out["gate_U"] = {c: dict(uniform={f: sum(sum(at.get((n, f"q{m}", c + "/gate U"), zero)[f] for m in range(4)) / 4 for n in eps) for f in fields}, best=sum(max([0, *menu(n, c + "/gate U")]) for n in eps)) for c in ("warm-clean", "warm-corrupt")}
    pick = lambda n, a: plans[n]["warm"][a]["pick"]
    for a, b in (("trace", "split"), ("trace", "uniform"), ("trace", "forecast"), ("trace", "admission"), ("R", "trace"), ("H", "trace"), ("H", "split"), ("risk_trace", "trace")):
        room, diff = [], []
        for n in eps:
            v = menu(n, "warm-clean")
            if max([0, *v]) - sum(v) / 4 > 0:
                room.append(n)
                if b == "uniform" or pick(n, a) != pick(n, b):
                    diff.append(n)
        other = out["uniform"]["warm-clean"] if b == "uniform" else out["arms"]["warm-clean"][b]
        mine = out["arms"]["warm-clean"][a]
        out["comparisons"][a + " - " + b] = dict(difference=mine["net"] - other["net"], extra_wrong=mine["new_wrong"] + mine["unsupported_new"] - other["new_wrong"] - other["unsupported_new"], episodes_with_headroom=len(room), of_which_different_choice=len(diff),
                                                 resolved=len(diff) >= 3, fallback_choices=sum(plans[n]["warm"][a].get("mode", "").startswith("fallback") for n in eps) if a in "RH" else None)
    for n in eps:
        out["episodes"][n] = dict(stratum=truth[n]["stratum"], prior_alive=len(plans[n]["prior_state"]["alive"]), prior_alive_on_true_links=truth[n]["prior_alive_on_true_links"], menu=menu(n, "warm-clean"), ceiling=at[n, "full rules", "ceiling"]["net"],
                                  choices={a: (plans[n]["menu"].index(pick(n, a)) if pick(n, a) else None) for a in ARMS + ("HU",)}, net={a: at[n, a, "warm-clean"]["net"] for a in ARMS + ("HU",)}, trace_rules=at[n, "trace", "warm-clean"]["rules"], gains_by_slot=at[n, "trace", "warm-clean"]["gains_by_slot"])
    # The first broken link of every supported target that stays unsolved under the best live state.
    why = Counter()
    for n in eps:
        best = max(range(4), key=lambda m: menu(n, "warm-clean")[m])
        got = {j: truth[n]["truth"][int(j)] for j in at.get((n, f"q{best}", "warm-clean"), zero)["rules"]}
        full = answers(n, dict(enumerate(truth[n]["truth"])))
        now = answers(n, {int(j): v for j, v in got.items()})
        for i, y in ref[n].items():
            if y and now[i] != y:
                why["reading: even the full rules miss it" if full[i] != y else "rule not earned"] += 1
            elif y:
                why["solved"] += 1
    out["first_broken_link_under_best_question"] = dict(why)
    b = [s for s in support if s["branch"] != "none"]
    out["guards"] = {k: [sum(bool(f(s)) for s in b), len(b)] for k, f in dict(restart_same=lambda s: s["restart_same"], duplicate_refused=lambda s: s["duplicate"][1] == 1 and s["duplicate"][2], withdrawn_equals_prior_state=lambda s: s["withdrawn_equals_prior_state"], replay_refused=lambda s: s["replay"] == "withdrawn" and s["replay_changes_nothing"],
                     unrelated_rule_kept=lambda s: s["unrelated_rule_kept"], wrong_scope_same_as_no_rule=lambda s: s["wrong_scope_same_as_no_rule"]).items()}
    same = lambda c, d: all(at[n, f"q{m}{''}", c]["net"] == at[n, f"q{m}", d]["net"] for n in eps for m in range(4))
    out["guards"]["removal_undoes_every_gain"] = all(at[n, f"q{m}", "warm-clean/rules removed on a copy"]["net"] == 0 for n in eps for m in range(4))
    out["guards"]["restoration_brings_it_back"] = same("warm-clean", "warm-clean/restored")
    out["guards"]["plain_table_same_rules"] = [sum(at[n, f"q{m}", "warm-clean"]["plain_table_same"] for n in eps for m in range(4)), 4 * len(eps)]
    kinds = Counter()
    for (n, a, c), t in at.items():
        if a in ("q0", "q1", "q2", "q3") and c in ("warm-clean", "warm-corrupt", "warm-clean/gate U", "warm-corrupt/gate U", "cold-clean", "cold-corrupt"):
            for v in t["rules"].values():
                kinds[c + ": " + v["kind"] + (", right" if v["value_right"] else ", WRONG")] += 1
            kinds[c + ": conflict"] += bool(t["conflict"])
    out["accepted_rules_over_all_questions"] = dict(sorted(kinds.items()))
    out["target_teacher_attempts"] = 0
    return out


if __name__ == "__main__":
    with ledger("score"):
        m = main()
    print(json.dumps(m, indent=1))
