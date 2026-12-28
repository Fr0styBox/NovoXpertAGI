"""Exploratory, written after the result was seen. Spent data only, no new story, reading or reply. python -B extra16.py"""
import sys; sys.path[:0] = ["<WORK>/brain016/run"]
from common16 import *
from collections import defaultdict, Counter
from study16 import views_of
from routing import rule_probes
R = HERE; L, S = load(R / "locked.json"), load(R / "scores.json")
gold, truth = load(SEALED / "gold.json")["stories"], {x["episode"]: x["truth"] for x in load(SEALED / "gold.json")["episodes"]}
eps, P, check = {x["episode"]: x for x in load(R / "episodes.json")}, load(R / "plans.json")["plans"], load(SEALED / "checker.json")
view, sib, memo = views_of(R), defaultdict(list), {}
for x in load(R / "siblings.json"): sib[x["episode"]].append(x["id"])
fc = {u: [f[0] for f in fs] for p in P.values() for u, fs in p["forecasts"].items()}
val = lambda a, r: 0 if a is None else 1 if a == r else -1


def net(n, rules):
    k = n, tuple(sorted(rules.items()))
    if k not in memo:
        t = table_of(eps[n]["pair"], {int(j): v for j, v in rules.items()})
        memo[k] = sum(val(solve(view(i)[0], view(i)[1], t)["answer"], gold[i]["answer"]) for i in sib[n])
    return memo[k]


def tests(u, rules, worlds):
    """Learned slots that this story can expose alone: every other slot stays as learned, and the forecast is known and different."""
    here, out = [i for i, w in enumerate(worlds) if all(w[int(j)] == v for j, v in rules.items())], []
    want = {fc[u][i] for i in here}.pop()
    for j in rules:
        if any(fc[u][i] not in (None, want) for i, w in enumerate(worlds) if w[int(j)] != rules[j] and all(w[int(m)] == v for m, v in rules.items() if m != j)):
            out.append(j)
    return out


def level(d):
    """snapshots -> episodes -> twin pairs"""
    e = defaultdict(list); [e[n].append(v) for n, v in d]
    t = defaultdict(list); [t[eps[n]["twin"]].append(sum(v) / len(v)) for n, v in e.items()]
    return {k: round(sum(v) / len(v), 4) for k, v in sorted(t.items())}


grades = {t["id"]: t["grade"] for a in L["attempts"].values() for t in a if t.get("id")}
def main():
    out, rows = {}, []
    for k, s in sorted(L["snapshots"].items()):
        if not s["rules"]: continue
        n = s["episode"]; worlds = [list(w) for w in product(*eps[n]["domains"])]
        for b in ("leftover", "fresh", "peer", "joint", "joint3"):
            el = s["probes"][b]["eligible"]; cover = {x["uid"]: tests(x["uid"], s["rules"], worlds) for x in el}
            wide = min(el, key=lambda x: (-len(cover[x["uid"]]), el.index(x)))["uid"] if el else None
            for policy, u in (("kit order", s["probes"][b]["pick"]), ("more learned slots first", wide)):
                x = next((x for x in el if x["uid"] == u), None)
                no = bool(x) and check[u] != x["expected"]
                kept = {} if no else s["rules"]
                held = {} if no else {j: v for j, v in s["rules"].items() if j in cover[u]} if u else s["rules"]
                rows.append(dict(episode=n, snapshot=k, grade=grades[k], kinds=s["kinds"], rules=len(s["rules"]), wrong_slots=[j for j, v in s["rules"].items() if truth[n][int(j)] != v], bank=b, policy=policy, pick=u, tests_slots=cover.get(u, []), outcome="stop" if not u else "dispute" if no else "match", net_after=net(n, kept), net_after_holding_back_untested=net(n, held), net_no_check=net(n, s["rules"]), net_no_lesson=net(n, {})))
    G = dict(stress=lambda r: "both, adaptive" in r["kinds"] and r["grade"] in ("wrong", "mixed"), clean=lambda r: "clean" in r["kinds"], mixed=lambda r: r["grade"] == "mixed", single_wrong=lambda r: r["grade"] == "wrong" and r["rules"] == 1)
    for g, f in G.items():
        for b in ("leftover", "fresh", "peer", "joint", "joint3"):
            for p in ("kit order", "more learned slots first"):
                r = [x for x in rows if f(x) and x["bank"] == b and x["policy"] == p]
                out[f"{g} | {b} | {p}"] = dict(snapshots=len(r), outcomes=dict(Counter(x["outcome"] for x in r)), no_lesson=sum(x["net_no_lesson"] for x in r), no_check=sum(x["net_no_check"] for x in r), net=sum(x["net_after"] for x in r), net_holding_back_untested=sum(x["net_after_holding_back_untested"] for x in r), net_by_twin=level([(x["episode"], x["net_after"]) for x in r]), held_by_twin=level([(x["episode"], x["net_after_holding_back_untested"]) for x in r]))
    kit = [x for x in rows if x["policy"] == "kit order" and x["outcome"] == "match" and x["wrong_slots"]]
    out["matches on wrong bundles"] = dict(n=len(kit), all_bundles_have_two_rules=all(x["rules"] == 2 for x in kit), wrong_slot_was_testable_by_the_probe=sum(any(j in x["tests_slots"] for j in x["wrong_slots"]) for x in kit))
    # Joint bank stops: could another endpoint of a story already in the bank separate the lesson from a rival?
    stops = []
    for k, s in sorted(L["snapshots"].items()):
        pr = s.get("probes", {}).get("joint")
        if not pr or pr["pick"]: continue
        n = s["episode"]; pair = eps[n]["pair"]; worlds = list(product(*eps[n]["domains"])); spent = {u for u, _ in s["receipts"]}
        ins = [w for w in worlds if all(w[int(j)] == v for j, v in s["rules"].items())]; outw = [w for w in worlds if w not in ins]
        true = tuple(truth[n]); found, first, tested = {}, None, 0
        for w in outw:
            for u in sorted(set(pr["bank"]) - spent):
                e, q, _ = view(u); ppl = sorted({x for a in e for x in a[:2]})
                for h in ppl:
                    for t in ppl:
                        if h == t or (h, t) == tuple(q) or (t, h) == tuple(q) or any(a[:2] in ((h, t), (t, h)) for a in e): continue
                        tested += 1
                        A = {solve(e, (h, t), table_of(pair, dict(enumerate(i))))["answer"] for i in ins}
                        if len(A) == 1 and None not in A and solve(e, (h, t), table_of(pair, dict(enumerate(w))))["answer"] not in (None, *A):
                            found.setdefault(worlds.index(w), []).append([u, h, t])
        miss = [i for i, w in enumerate(worlds) if w in outw and i not in found]
        stops.append(dict(episode=n, snapshot=k, grade=grades[k], kinds=s["kinds"], rules=s["rules"], first_missing_alternative=worlds.index(outw[0]), rivals=len(outw), rivals_that_another_endpoint_could_separate=sorted(found), examples={str(i): v[0] for i, v in found.items()}, endpoints={str(i): len(v) for i, v in found.items()}, still_missing=miss, would_expose_the_wrong_rule=worlds.index(true) in found if grades[k] != "right" else None, tried=tested))
    out["stops_of_the_joint_bank"] = stops
    (BASE / "review").mkdir(exist_ok=True); save(BASE / "review/extra.json", out); save(BASE / "review/extra-rows.json", rows)
    for k, v in out.items(): print(k, v if k[0] in "mscj" and not k.startswith("stops") else "")
    for s in stops: print({k: v for k, v in s.items() if k not in ("examples", "rules")})


if __name__ == "__main__":
    with ledger("exploratory: probes by slot, other endpoints"):
        main()
