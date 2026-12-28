"""Apply the rules of PREREG-B.md to saved results.  python -B score_b.py [--design]    writes scores.json"""
import argparse, json, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, "<WORK>/opt06/learn02")
from common import SEEDS, load, save

B = Path(__file__).resolve().parent
ARMS = ("zero", "state", "narrow", "freq", "blind", "random", "freq_native", "told")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--design", action="store_true")
    root = B / ("test" if p.parse_args().design else "main")
    panels = {f.stem: load(f) for f in sorted((root / "panel").glob("*.json"))}
    journal = {f.stem: load(f) for f in sorted((root / "journal").glob("*.json"))}
    gold, rules = load(root / "data/gold.json"), load(root / "data/panel.json")["rules"]
    out = dict(panel={}, verdicts={})
    rev = lambda d: [r for r in d["rows"] if r["kind"] == "reversal"]
    for t, d in panels.items():
        out["panel"][t] = dict(exact=[d["exact"], d["stories"]], settling_question_available=[sum(d["useful"].values()), len(d["useful"])], **{
            a: {k: round(sum(r["arms"][a].get(k, 0) for r in rev(d)), 2) for k in ("gained", "lost", "newly_wrong", "asked", "net")} for a in ARMS})
        for a in ("state", "narrow", "freq", "blind"):
            out["panel"][t][a]["right_question"] = sum(r["picks"][a] == r["wants"] for r in rev(d))
            m = Counter()
            for r in rev(d):
                m.update(r["arms"][a]["matrix"])
            out["panel"][t][a]["matrix"] = dict(m)
    g = panels["gold"]["rows"]
    choice = {a: dict(reversals=sum(r["picks"][a] == r["wants"] for r in g if r["kind"] == "reversal"), of=sum(r["kind"] == "reversal" for r in g),
                      stopped=sum(r["picks"][a] is None for r in g if r["kind"] != "reversal"), controls=sum(r["kind"] != "reversal" for r in g)) for a in ("state", "narrow")}
    out["verdicts"]["state-dependent choice"] = dict(choice, positive=choice["state"]["reversals"] == choice["state"]["of"] and choice["state"]["stopped"] == choice["state"]["controls"])

    menus = load(root / "menus-result.json")
    margin = lambda v, a: v["arms"][a]["right"] - v["arms"][a]["wrong"]
    useful = {}
    for a in ("narrow", "state"):
        d = {r: v["derivable"] for r, v in menus.items()}
        pooled = lambda what, arm: sum(what(v, arm) for v in d.values()) / len(d)
        net = lambda v, arm: v["arms"][arm]["net"]
        wins = sum(margin(v, a) > margin(v, "random") + 1e-9 and margin(v, a) > margin(v, "freq") + 1e-9 for v in d.values())
        useful[a] = dict(rules_won=wins, of=len(d), pooled_right_minus_wrong={x: round(pooled(margin, x), 3) for x in (a, "random", "freq", "blind", "freq_native", "best")},
                         pooled_net={x: round(pooled(net, x), 3) for x in (a, "random", "freq", "blind", "freq_native", "best", "zero")})
        useful[a]["positive"] = wins >= 7 and pooled(net, a) > max(pooled(net, "random"), pooled(net, "freq")) and pooled(margin, a) >= pooled(margin, "freq_native")
    out["verdicts"]["more useful choices"] = useful

    won, checks, support = Counter(), Counter(), {}
    for q in rules:
        j = journal["+".join(q["pair"])]
        support["+".join(q["pair"])] = j["independent support survives"]
        good = []
        for e in j["episodes"]:
            checks.update({(k, v): 1 for k, v in e["checks"].items()})
            checks["choice as expected", e["right"]] += 1
            if e["kind"] == "reversal":
                ok = lambda i: e["answers"][i] == ["answered", gold[i]["target"]]
                need = [i for i in q["targets"] if gold[i]["group"] == "need"]
                steady = [i for i in q["targets"] if gold[i]["group"] in ("reverse", "noneed")]
                silent = [i for i in q["targets"] if gold[i]["group"] in ("scope", "trap")]
                good.append(sum(map(ok, need)) >= 5 and all(map(ok, steady)) and all(e["answers"][i][0] != "answered" for i in silent))
        won["+".join(q["pair"])] = all(good)
    out["verdicts"]["transfer"] = dict(rules=dict(won), positive=sum(won.values()) >= 3)
    out["verdicts"]["reversibility"] = dict(checks={f"{k}: {v}": n for (k, v), n in sorted(checks.items(), key=str)}, support=support,
                                            positive=not any(v is False for _, v in checks) and all(v is not False for v in support.values()))
    pairs = [(out["panel"][f"ergt_identity-{s}"]["state"]["net"], out["panel"][f"ergt_identity-{s}-shuffled"]["state"]["net"]) for s in SEEDS if f"ergt_identity-{s}-shuffled" in panels]
    out["verdicts"]["dependence on geometry"] = dict(own_and_shuffled_net=pairs, positive=len(pairs) == 4 and all(a > b for a, b in pairs))
    out["stream"] = {f.stem: {r: {m: {k: v.get(k, 0) for k in ("requests", "correct", "wrong", "abstained", "requests_on_unsupported", "lesson")} for m, v in x.items()} for r, x in load(f).items()}
                     for f in sorted((root / "stream").glob("*.json"))}
    s = out["stream"]["gold"].values()
    out["verdicts"]["reduced assistance"] = dict(requests=[(x["carried"]["requests"], x["reset"]["requests"]) for x in s],
        positive=all(x["carried"]["requests"] < x["reset"]["requests"] and x["carried"]["correct"] >= x["reset"]["correct"] and x["carried"]["wrong"] <= x["reset"]["wrong"] for x in s))
    save(root / "scores.json", out)
    print(json.dumps(out["verdicts"], indent=1))
    for t, v in out["panel"].items():
        print(t, "exact", v["exact"], "useful question available", v["settling_question_available"], {a: (v[a]["net"], v[a]["newly_wrong"], v[a].get("right_question")) for a in ARMS})
    print(json.dumps(out["stream"]))


if __name__ == "__main__":
    main()
