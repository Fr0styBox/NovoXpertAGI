"""Puts part-*.json and leak.json together -> recount.json, with the comparison of the third-question census and the reach of the primary test."""
import json
B = "<local>"; load = lambda p: json.load(open(p, encoding="utf-8"))
M, D = load(B + "main/run/metrics.json"), load(B + "main/run/decision.json")
P = {r: load(B + f"review/part-{r}.json") for r in ("21101-B", "21101-A", "21101-S", "22307-B")}
out = dict(leak=load(B + "review/leak.json"), routes=P)
p = P["21101-B"]["contrasts"]["mixed | truthful | F3 - UNI"]
out["decision"] = dict(recount={k: p[k] for k in ("mean", "interval", "pairs", "without_best_pair", "by_pair")}, reported={k: D[k] for k in ("mean", "interval", "pairs", "without_best_pair", "reading", "third_questions")}, by_pair_equal=p["by_pair"] == D["by_pair"])
clear = lambda i: (i[0] > 1e-12, i[1] < -1e-12)
out["interval_reading_differs"] = [(r, k) for r in P for k, v in P[r]["contrasts"].items() if v["pairs"] and clear(v["interval"]) != clear(v["reported"]["interval"])]
out["interval_largest_difference_at"] = {r: max(P[r]["contrasts"].items(), key=lambda x: x[1].get("difference_interval", 0))[0] for r in P}
out["third_census"] = {}
for r in P:
    for s in ("clean", "mixed", "two wrong"):
        a, b = P[r]["third"][s], M[r]["challenge"][s]["third"]
        x = (a["asked"], a["more_than_one_eligible"], a["different_choice"], sum(a["no_third"].values())); y = (b["asked"], b["more_than_one_eligible"], b["another_question"], sum(b["not_asked"].values()))
        out["third_census"][f"{r} | {s}"] = dict(fields="asked, more than one eligible, another question, not asked", recount=x, reported=y, equal=x == y, recount_reasons=a["no_third"], reported_reasons=b["not_asked"])
n = p["pairs"]; k = len({x["pair"] for x in P["21101-B"]["third"]["mixed"]["rows"]})
reach = lambda k: (1 - k / n) ** n                                       # share of draws without any of k non-zero pairs
out["reach"] = dict(pairs=n, pairs_with_a_third_question=k, share_of_draws_without_them={str(i): round(reach(i), 4) for i in range(1, 6)}, least_positive_pairs_for_an_interval_above_zero=next(i for i in range(1, n) if reach(i) < .025))
json.dump(out, open(B + "review/recount.json", "w"), indent=1)
print({k: out[k] for k in ("decision", "interval_reading_differs", "interval_largest_difference_at", "reach")}); [print(k, v) for k, v in out["third_census"].items()]
for r in P: print(r, P[r]["digest_ok"], P[r]["largest_difference"], P[r]["tables"], P[r]["forecast_check"], P[r]["tree_check"])
for r in P: print(r, [(k, v["third"]["asked"], v["third"]["any_eligible_differs_from_F3"], v["mean"]) for k, v in P[r]["alternatives"].items()])
