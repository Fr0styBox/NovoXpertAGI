"""After the result, exploratory: the damaged target, inverse-only gains, rivals, overlap, an example. python -B extra14.py"""
from common14 import *
from collections import Counter
from plan14 import donors


def main():
    gold, plans, asks, out = load(SEALED / "gold.json"), load(HERE / "plans.json")["plans"], load(HERE / "asks.json"), load(HERE / "outcome.json")
    eps, items = {x["episode"]: x for x in load(HERE / "episodes.json")}, {i["id"]: i for i in load(HERE / "items.json")}
    rows = {(r := json.loads(l))["id"]: r for l in open(HERE / "panel.jsonl")}
    S, res = gold["stories"], {}
    index = lambda i: {x: a for a, x in enumerate(items[i]["people"])}
    true = {i: {(index(i)[a], index(i)[b], w) for a, w, b in S[i]["edges"]} for i in S}
    read = {i: {tuple(e) for e in rows[i]["edges"]} for i in S}
    res["reading"] = {role: dict(stories=len(g), exact=sum(read[i] == true[i] for i in g), missing=sum(len(true[i] - read[i]) for i in g), extra=sum(len(read[i] - true[i]) for i in g), links=sum(len(true[i]) for i in g))
                      for role in sorted({s["role"] for s in S.values()}) for g in [[i for i in S if S[i]["role"] == role]]}
    # Targets that got worse, and every target the full rules miss.
    res["damage"], res["full_rules_miss"], keys = [], [], Counter()
    for n, p in plans.items():
        pair, u = eps[n]["pair"], p["warm"]["trace"]["pick"]
        name = f"{n}.q{p['menu'].index(u)}" if u else n + ".none"
        base, got = out["ask"][n + ".none"]["after"], out["ask"][name]["after"]
        rules = {j: v for j in (0, 1) if (v := out["admit"][name]["rules"].get("+".join(SLOTS[pair[j]][0])))}
        full = table_of(pair, dict(enumerate(next(x for x in gold["episodes"] if x["episode"] == n)["truth"])))
        for i, x in asks[n]["targets"].items():
            y, q, e = S[i]["answer"], x["query"], [tuple(z) for z in x["edges"]]
            if y and solve(e, q, full)["answer"] != y:
                res["full_rules_miss"].append(dict(episode=n, role=S[i]["role"], k=S[i]["k"], outcome=solve(e, q, full)["status"], missing=len(true[i] - read[i]), extra=len(read[i] - true[i])))
            if base[i] == y and got[i] != y:
                t = table_of(pair, rules)
                one = lambda table: {w: c for w, c in rivals.independent_costs(e, q, lambda a, b: K.compose(a, b, table)).items()}
                res["damage"].append(dict(episode=n, role=S[i]["role"], k=S[i]["k"], links_read_right=read[i] == true[i], missing=len(true[i] - read[i]), extra=len(read[i] - true[i]), right_answer_cost=[one(partial(pair)).get(y), one(t).get(y)], other_answers_cost=[sorted(c for w, c in one(z).items() if w != y) for z in (partial(pair), t)],
                                          on_true_links=[solve(sorted(true[i]), q, z)["answer"] == y for z in (partial(pair), t)]))
            if y and base[i] != y and got[i] == y:
                # Does the gain need the key the donors used, or only its inverse partner?
                used = set()
                for d in (p["prior"], u):
                    ed, dq = [tuple(z) for z in rows[d]["edges"]], tuple(index(d)[a] for a in items[d]["question"])
                    tr = trace(ed, dq, lambda a, b: K.compose(a, b, full), lambda es: K.solve(sorted(es), *dq, full))
                    used |= joins(tr)
                half = dict(partial(pair))
                for j, v in rules.items():
                    half.update({k: w for k, w in fill(pair[j], v).items() if k in used})
                keys["donor key is enough" if solve(e, q, half)["answer"] == y else "needs the inverse partner no donor used"] += 1
    res["gains_by_key"] = dict(keys)
    riv, c = load(HERE / "rivals.json"), Counter()
    slots = {}
    for n, v in riv.items():
        for r in v:
            c["decisions"] += 1
            c["status " + r["decision"]["status"]] += 1
            c["pattern " + r["views"]["pattern"]] += 1
            c["with a losing label"] += sum(x is not None for x in r["decision"]["terms"].values()) > 1
            if r["decision"]["answer"]:
                w = r["decision"]["terms"][r["decision"]["answer"]]
                c["winner: several masks"] += len(w["masks"]) > 1
                c["winner: no single proof uses the union"] += not w["union_witnessed"]
                c["winner: slot pair on no common proof"] += bool(rivals.disagreeing_pairs(w["masks"]))
    res["rivals"] = dict(c)
    old, chains = set(), {}
    def chain(i, it, edges, people):
        q = [people.index(x) for x in it["question"]]
        return tuple(sorted(w for _, _, w in edges)), K.WORDS.index(S[i]["answer"]) if S[i]["answer"] else None
    for f, g in (("<WORK>/brain013/run/", "<WORK>/brain013/sealed/checker.json"),):
        for i, e in load(g).items():
            old.add(tuple(sorted(w for _, w, _ in e)))
    res["overlap"] = dict(same_multiset_of_relation_words_as_a_01_3_story=sum(tuple(sorted(w for _, w, _ in S[i]["edges"])) in old for i in S), stories=len(S), distinct_chains=len({tuple(s["words"]) for s in S.values()}),
                          targets_with_a_donor_chain=sum(any(S[i]["words"] == S[d]["words"] for d in S if S[d]["role"] in ("prior", "menu")) for i in S if S[i]["role"].startswith("slot")), wording_used_before=0)
    res["menu_rules_on_true_links"] = {x["episode"]: list(x["admitting_on_true_links"].values()) for x in gold["episodes"]}
    # Episode 3: why no question earned a rule although one could with perfect reading.
    x = next(x for x in gold["episodes"] if x["episode"] == "e3")
    res["episode_3"] = [dict(role=S[u]["role"], could_earn=x["admitting_on_true_links"].get(u), missing=len(true[u] - read[u]), extra=len(read[u] - true[u]), unknown=sum(a is None for a, _ in plans["e3"]["forecasts"][u]), forecasts=len(plans["e3"]["forecasts"][u])) for u in (plans["e3"]["prior"], *plans["e3"]["menu"])]
    save(HERE / "extra.json", res)
    print(json.dumps(res, indent=0))


def joins(tr):
    stack, seen, out = list(tr.roots), set(), set()
    while stack:
        x = stack.pop()
        if x in seen or tr.costs[x] == 1:
            continue
        seen.add(x)
        for a, b in tr.parents[x]:
            out.add((K.LEXICON[a[2]][0], K.LEXICON[b[2]][0]))
            stack += [a, b]
    return out


if __name__ == "__main__":
    with ledger("exploratory diagnostics"):
        main()
