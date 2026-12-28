"""Selectors. Opens items (donors only), readings, the partial tables and the prior receipts. No target, no gold. python -B plan14.py"""
from common14 import *

ARMS = ("trace", "admission", "forecast", "split", "risk_trace", "path")


def donors(folder=HERE, receipts=None):
    """{episode: dict(pair, domains, prior, menu, rows)} as far as a selector may see."""
    sys.path.append("<WORK>/brain012/run")
    import common12 as c12
    risk = load(HERE / "risk.json")["risk"]
    rows = {(r := json.loads(l))["id"]: r for l in (folder / "panel.jsonl").read_text().splitlines()}
    out = {x["episode"]: dict(pair=tuple(x["pair"]), domains=tuple(map(tuple, x["domains"])), menu=[], prior=None, rows={}) for x in load(folder / "episodes.json")}
    texts = {i["id"]: i for i in load(folder / "items.json")}
    for given in load(folder / "donors.json"):                   # the only stories a selector opens
        i = {**texts[given["id"]], **given}
        e = out[i["episode"]]
        edges, q = [tuple(x) for x in rows[i["id"]]["edges"]], tuple(i["people"].index(n) for n in i["question"])
        s = c12.Story(dict(id=i["id"], k=0, genders={n: i["genders"][n] for n in i["people"]}, question=i["question"], text=i["text"]), edges, rows[i["id"]]["margins"])
        alert = any(c.inverse_alert or c.no_text_support for c in s.claims.values())
        e["rows"][i["id"]] = dict(edges=edges, query=q, alert=alert, donor=donor(i["id"], "family-" + i["id"], edges, q, e["pair"], e["domains"], risk["alert" if alert else "plain"]))
        if i["given"]:
            e["prior"] = i["id"]
        else:
            e["menu"].append(i["id"])
    for e in out.values():
        e["menu"].sort()
        if receipts:
            e["receipt"] = (e["prior"], receipts[e["prior"]])
    return out


def callback(e, table_base):
    """solve(uid, installed) on the donor's own predicted links: the partial table plus exactly the given slot values."""
    def run(uid, installed):
        r = e["rows"][uid]
        return solve(r["edges"], r["query"], table_of(e["pair"], installed, table_base))["answer"]
    return run


def shelf(n=100):
    """Old stories nobody labels here: n stored 01.3 readings in hash order, as (links, question). No answer is opened."""
    R = "<WORK>/brain013/run/"
    items = {i["id"]: i for i in load(R + "items.json")}
    rows = sorted((json.loads(l) for l in open(R + "panel.jsonl")), key=lambda r: tie("shelf", r["id"]))[:n]
    return [([tuple(x) for x in r["edges"]], tuple(list(items[r["id"]]["genders"]).index(p) for p in items[r["id"]]["question"])) for r in rows]      # 01.3 indexed people by this stored order


NOTHING = "(no unique answer)"


def strict(brain):
    """Gate U (mine, simulated only): a completion under which the story has no unique answer is ruled out by a checked answer. Trusts the reading more."""
    return Bridge([sorted({w[j] for w in brain.worlds}, key=[w[j] for w in brain.worlds].index) for j in brain.slots],
                  [Donor(d.uid, d.root, tuple(Forecast(f.answer or NOTHING, f.slots) for f in d.predictions), d.risk) for d in brain.d.values()])


def history_rank(brain, obs, menu, e, old, cache, salt):
    """Arm H (mine): expected number of old unlabelled stories that a newly admitted rule opens. Falls back to split."""
    base = partial(e["pair"])
    def opened(rules):
        k = tuple(sorted(rules.items()))
        if k not in cache:
            t = table_of(e["pair"], rules, base)
            cache[k] = sum(solve(g, q, t)["answer"] is not None for g, q in old)
        return cache[k]
    have = (lambda st: st["rules"] if obs else brain.sandbox_only(st))
    prior, scores = brain.state(obs), {}
    for u in menu:
        v, branches = 0, {}
        for a in sorted({brain.d[u].predictions[i].answer for i in prior["alive"]} - {None, NOTHING}):
            n = sum(brain.d[u].predictions[i].answer == a for i in prior["alive"])
            gain = opened(have(brain.state(obs + ((u, a),)))) - opened(have(prior))
            branches[a] = [n, gain]
            v += n * gain
        scores[u] = dict(score=[v, len(prior["alive"])], branches=branches)
    best = min(menu, key=lambda u: (-scores[u]["score"][0], sha_text(salt + "|" + u), u))
    if scores[best]["score"][0] <= 0:
        return brain.rank(obs, menu, policy="split", salt=salt)[0], dict(mode="fallback_split", ranking=scores)
    return best, dict(mode="history", ranking=scores)


def sha_text(x):
    from hashlib import sha256
    return sha256(x.encode()).hexdigest()


def plan(e, obs, menu, old=(), cache=None):
    salt = "brain-014-v1"
    brain = Bridge(e["domains"], [e["rows"][u]["donor"] for u in ([e["prior"]] if obs else []) + list(menu)])
    out = {}
    for a in ARMS:
        pick, score = brain.rank(obs, menu, policy=a, salt=salt)
        out[a] = dict(pick=pick, scores=score)
    pick, info = choice.rank(brain, obs, menu, callback(e, partial(e["pair"])), salt)
    out["R"] = dict(pick=pick, **info)
    pick, info = history_rank(brain, obs, menu, e, old, {} if cache is None else cache, salt)
    out["H"] = dict(pick=pick, **info)
    if obs:
        pick, info = history_rank(strict(brain), obs, menu, e, old, cache, salt)
        out["HU"] = dict(pick=pick, gate="U", **info)
    return brain, out


def views(e):
    """Rival proofs of every donor under every completion, checked by a second cost algorithm, and the four views."""
    out, base = [], partial(e["pair"])
    for uid, r in sorted(e["rows"].items()):
        for w in product(*e["domains"]):
            t = table_of(e["pair"], dict(enumerate(w)), base)
            comp = lambda a, b: K.compose(a, b, t)
            tr = trace(r["edges"], r["query"], comp, lambda es: K.solve(sorted(es), *r["query"], t))
            cat = rivals.catalogue(tr, r["query"], join_index(e["pair"]), words=K.WORDS, reference=rivals.independent_costs(r["edges"], r["query"], comp), include_dag=True)
            out.append(dict(donor=uid, completion=list(w), decision=cat, views=choice.four_views(callback(e, base), uid, {}, dict(enumerate(w)))))
    return out


def decide(folder, receipts, old, only=None):
    eps, plans = donors(folder, receipts), {}
    for n, e in eps.items():
        obs, cache = (e["receipt"],), {}
        brain, warm = plan(e, obs, e["menu"], old, cache)
        cold = plan(e, (), e["menu"], old, cache)[1]
        again = plan(e, obs, list(reversed(e["menu"])), old, cache)[1]
        st = brain.state(obs)
        plans[n] = dict(warm=warm, cold=cold, menu=e["menu"], prior=e["prior"], menu_order_changes_nothing=all(again[a]["pick"] == warm[a]["pick"] for a in warm),
                        prior_state=dict(alive=list(st["alive"]), conflict=st["conflict"], unique=st["unique"], support={j: list(v) for j, v in st["support"].items()}, rules=st["rules"]),
                        forecasts={u: [[f.answer, sorted(f.slots)] for f in r["donor"].predictions] for u, r in e["rows"].items()}, alerts={u: r["alert"] for u, r in e["rows"].items()},
                        risk={u: r["donor"].risk for u, r in e["rows"].items()})
    return eps, plans


def picks(plans):
    return {n: {c: {a: v["pick"] for a, v in p[c].items()} for c in ("warm", "cold")} for n, p in plans.items()}


def main(folder=HERE, sealed=SEALED):
    receipts, old = load(sealed / "receipts.json"), shelf()       # the prior donors' released answers and nothing else
    eps, plans = decide(folder, receipts, old)
    plans = json.loads(json.dumps(plans))
    save(folder / "plans.json", dict(plans=plans, digest=digest(plans)))
    save(folder / "rivals.json", {n: views(e) for n, e in eps.items()})
    save(folder / "guards.json", guards(folder, receipts, old, eps, plans))
    return plans


def guards(folder, receipts, old, eps, plans):
    """Tests that the choice depends on earlier evidence only. Run before any reply is opened."""
    base, out = picks(plans), {}
    out["menu_order"] = all(p["menu_order_changes_nothing"] for p in plans.values())
    # Targets renamed and their readings removed: the selector must not notice.
    tmp = folder / "guard"
    tmp.mkdir(exist_ok=True)
    mine = {d["id"] for d in load(folder / "donors.json")}
    save(tmp / "items.json", [i if i["id"] in mine else dict(i, id="renamed-" + str(n)) for n, i in enumerate(load(folder / "items.json"))])
    (tmp / "panel.jsonl").write_text("".join(l + "\n" for l in (folder / "panel.jsonl").read_text().splitlines() if json.loads(l)["id"] in mine))
    for f in ("donors.json", "episodes.json"):
        save(tmp / f, load(folder / f))
    out["targets_removed_and_renamed"] = picks(decide(tmp, receipts, old)[1]) == base
    # Another valid earlier answer: at least some choices must be free to move.
    other, moved = dict(receipts), 0
    for n, e in eps.items():
        said = sorted({f.answer for f in e["rows"][e["prior"]]["donor"].predictions} - {None, receipts[e["prior"]]})
        if said:
            obs = ((e["prior"], said[0]),)
            moved += plan(e, obs, e["menu"], old, {})[1]["trace"]["pick"] != base[n]["warm"]["trace"]
    out["episodes_where_another_prior_answer_moves_trace"] = moved
    # Matched synthetic pair: the same two questions, the earlier evidence on the other slot.
    F = lambda s, slot: tuple(Forecast(w[slot], frozenset({slot})) for w in product("xy", "xy"))
    both = [Donor("p", "rp", F("p", 0)), Donor("q", "rq", F("q", 1)), Donor("a", "ra", F("a", 0)), Donor("b", "rb", F("b", 1))]
    b = Bridge((("x", "y"), ("x", "y")), both)
    out["reversal"] = [b.rank((("p", "x"),), ("a", "b"))[0], b.rank((("q", "x"),), ("a", "b"))[0]] == ["a", "b"]
    out["uninformative_menu_stops"] = Bridge((("x", "y"), ("x", "y")), [both[0], Donor("n", "rn", (Forecast(None, frozenset()),) * 4)]).rank((("p", "x"),), ("n",))[0] is None
    out["selector_files"] = ["items.json (donor rows)", "donors.json", "episodes.json", "panel.jsonl (donor rows)", "receipts.json"]
    return out


if __name__ == "__main__":
    with ledger("plans"):
        p = main()
    for n, x in p.items():
        i = lambda v: x["menu"].index(v["pick"]) if v["pick"] else None
        print(n, "warm", {a: i(v) for a, v in x["warm"].items()}, x["warm"]["R"]["mode"], x["warm"]["H"]["mode"], "cold", {a: i(v) for a, v in x["cold"].items()}, x["cold"]["R"]["mode"])
    print(load(HERE / "guards.json"))
