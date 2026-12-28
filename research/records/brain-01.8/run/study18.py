"""Lessons, locked questions, replies, all readouts. python -B study18.py lock|score [folder sealed [lite [main folder for a fixed menu]]]"""
from common18 import *
from policy18 import *
from collections import Counter, defaultdict
import study17_lessons as base

NOISE = 1 / 20


def raw(x):
    """Reply rule of 01.7: the family tree for people of the chain, the table on true links for the others."""
    return x["tree"] if x["in_tree"] else x["composition"]


def strict(x):
    """Primary rule for challenges, fixed before the panel: a reply only where full composition on true links is definite and the family tree, where it covers both people, says the same."""
    return None if x["composition"] is None or x["in_tree"] and x["tree"] != x["composition"] else x["composition"]


def kind(x):
    if x["composition"] is None:
        return "tree only" if x["tree"] is not None else "no answer"
    return "composition only" if not x["in_tree"] else "tree says no relation" if x["tree"] is None else "agree" if x["tree"] == x["composition"] else "different definite answers"


def stress(n, ep, desk, truth):
    """Pairs of false receipts from one false world, real gate, read links. Tiers: 1 the real flow (prior first, ranked second); 2 any story first, ranked second;
    3 every pair of stories, without a selector. The second story is ranked again for every first reply."""
    W, D = desk.W, desk.standard
    true, all_ = W.index(tuple(truth)), [ep["prior"], *ep["menu"], *ep["unscreened"], *ep["stress"]]
    B, rows_, found = bridge(ep["domains"], [D[u] for u in all_]), [], {}
    def attempt(tier, f, w, s):
        x, y = D[f].ans[w], s and D[s].ans[w]
        row = dict(episode=n, tier=tier, world=w, both_wrong_world=all(a != b for a, b in zip(W[w], truth)), first=f, second=s, screened=bool({f, s} & set(ep["stress"])))
        if x is None or y is None:
            return rows_.append(dict(row, result="rejected", why="no definite answer" if s or x is None else "no second story"))
        rules, support, alive = gate(W, [(D[f], x), (D[s], y)])
        bad = sum(truth[j] != v for j, v in rules.items())
        row["result"] = "rejected" if not rules else "right" if not bad else "both wrong" if bad == 2 else "one wrong slot" if len(rules) == 1 else "mixed"
        if not rules:
            row["why"] = "the gate forces no slot"
        rows_.append(row)
        if bad == 2:
            r = sorted([[f, x], [s, y]])
            k = tie("snapshot", n, sorted(map(tuple, r)))[:12]
            t = found.setdefault(k, dict(id=k, episode=n, receipts=r, rules=rules, support={j: sorted(v) for j, v in support.items()}, alive=sorted(alive), kinds=[], grade="stress", screened=row["screened"]))
            t["kinds"] = sorted({*t["kinds"], f"tier {tier}"})
    for w in range(len(W)):
        if w == true:
            continue
        for f in all_:
            a = D[f].ans[w]
            pool = [u for u in all_[1:] if u != f]
            s = B.rank(((f, a),), pool, policy="trace")[0] if a else None
            attempt(2, f, w, s)
            if f == ep["prior"]:
                s1 = B.rank(((f, a),), ep["menu"], policy="trace")[0] if a else None
                attempt(1, f, w, s1)
        for f, s in combinations(all_, 2):
            attempt(3, f, w, s)
    return rows_, found


def lock(folder=HERE, sealed=BASE / "sealed", lite=None, menu=None):
    folder, sealed = Path(folder), Path(sealed)
    if (folder / "locked.json").exists():
        raise SystemExit("Already locked")
    stories, reg, answers, gold = view_of(folder), load(folder / "registry.json"), load(sealed / "answers.json"), load(sealed / "gold.json")
    fixed = load(Path(menu) / "locked.json")["episodes"] if menu else None
    ask = lambda u: raw(answers[u]["{},{}".format(*stories(u)[1])])                 # receipts keep the meaning of 01.7
    out, extra, began = {}, {}, time.time()
    for ep in load(folder / "episodes.json"):
        n = ep["episode"]
        desk = desk_of(ep, stories, reg, menu=fixed and fixed[n]["seen"]["where"])
        tried, S = base.snapshots(n, ep, desk, ask, gold["truth"][n])
        for s in S.values():
            if s["rules"]:
                s["plan"] = base.questions(desk, ep, s)
        out[n] = dict(pair=ep["pair"], twin=ep["twin"], domains=ep["domains"], prior=ep["prior"], menu=ep["menu"], unscreened=ep["unscreened"], attempts=tried, snapshots=S, seen=base.shown(desk, ep))
        out[n]["selector_input"] = digest(out[n]["seen"])
        if not lite:
            wide = desk_of(dict(ep), stories, reg, ep["stress"])
            wide.more = desk.more
            tried, T = stress(n, ep, wide, gold["truth"][n])
            for s in T.values():
                s["plan"] = base.questions(wide, ep, s)
                wide.where.update({u: v for u, v in desk.where.items()})
            extra[n] = dict(attempts=tried, snapshots=T, stories={u: [d.uid, d.root, d.ans, [sorted(s) for s in d.slots]] for u, d in wide.standard.items() if u in ep["stress"]},
                            other={u: {x: [d.uid, d.root, d.ans, [sorted(s) for s in d.slots]] for x, d in m.items()} for u, m in wide.more.items()}, where=wide.where)
    body = json.loads(json.dumps(dict(episodes=out, stress=extra)))
    save(folder / "locked.json", dict(body, digest=digest(body), seconds=round(time.time() - began, 1)))
    for n, e in body["episodes"].items():
        m = [s for s in e["snapshots"].values() if s["rules"]]
        t = body["stress"].get(n, dict(attempts=[], snapshots={}))
        print(n, e["pair"], dict(Counter(s["grade"] for s in e["attempts"] if "grade" in s)), "with rules", len(m), "stop", sum(not s["plan"]["first"]["pick"] for s in m), "| stress lessons", len(t["snapshots"]), "stop", sum(not s["plan"]["first"]["pick"] for s in t["snapshots"].values()),
              {f"tier {k}": sum(a["result"] == "both wrong" for a in t["attempts"] if a["tier"] == k) for k in (1, 2, 3)})
    print("lock", round(time.time() - began, 1), "s")


def sets_of(ep):
    return [{j: v for j, v in enumerate(w) if v is not None} for w in product(*[(None, *d) for d in ep["domains"]])]


def tables(folder, eps, tell):
    """Every sibling under every rule set its episode can ever serve and every readout."""
    sib = defaultdict(list)
    for s in load(folder / "siblings.json"):
        sib[s["episode"]].append(s["id"])
    out, solved = [], 0
    for ep in eps:
        rest = L.partial(ep["pair"])
        for u in sorted(sib[ep["episode"]]):
            r = Reader(tell(u), L.words, L.inverse)
            f = Solver(L, tell(u), tuple(ep["pair"]), rest)
            for t in sets_of(ep):
                by, hit = r.answers(lambda g: f(g, t))
                z = f(r.g["A"], t)
                out.append(dict(episode=ep["episode"], case=u, rules=key(t), answer=z["answer"], status=z["status"], cost=z["cost"], by=by, hit=hit))
            solved += f.solved
    return out, solved


def doubtful(desk, stories, pair, uid, worlds):
    """Is this question's own story in doubt? True if the read graph and its reciprocal part answer differently in one of the given worlds."""
    d, a, b = desk.where[uid] if uid in desk.where else (uid, *stories(uid)[1])
    e, _, sex = stories(d)
    g, pairs, _, _ = views(e, dict(enumerate(sex)), dict(words=L.words, inverse=L.inverse))
    rest = L.partial(pair)
    return any(L.solve(g, (a, b), t)["answer"] != L.solve(pairs, (a, b), t)["answer"] for i in worlds for t in [L.table(pair, dict(enumerate(desk.W[i])), rest)])


def score(folder=HERE, sealed=BASE / "sealed", lite=None, menu=None):
    folder, sealed, began = Path(folder), Path(sealed), time.time()
    locked = load(folder / "locked.json")
    if digest({k: locked[k] for k in ("episodes", "stress")}) != locked["digest"] or (folder / "runs.jsonl").exists():
        raise SystemExit("The lock changed or was scored already")
    stories, reg, answers, gold, eps = view_of(folder), load(folder / "registry.json"), load(sealed / "answers.json"), load(sealed / "gold.json"), load(folder / "episodes.json")
    T, solved = tables(folder, eps, readings(folder))
    (folder / "tables.jsonl").write_text("".join(json.dumps(r) + "\n" for r in T))
    print("tables", len(T), "solved", solved, round(time.time() - began, 1), "s", flush=True)
    runs, hist = [], []
    fixed = load(Path(menu) / "locked.json")["episodes"] if menu else None
    for ep in eps:
        n, truth = ep["episode"], gold["truth"][ep["episode"]]
        desk, pair = desk_of(ep, stories, reg, ep.get("stress", ()) if not lite else (), fixed and fixed[n]["seen"]["where"]), tuple(ep["pair"])
        true, W = desk.W.index(tuple(truth)), desk.W
        for u in [*ep["menu"], *ep["unscreened"]]:
            desk.extra(u)
        note, memo = {}, {}
        def entry(u):
            d, a, b = desk.where[u] if u in desk.where else (u, *stories(u)[1])
            return answers[d][f"{a},{b}"]
        def in_doubt(u, worlds):
            k = u, tuple(worlds)
            if k not in memo:
                memo[k] = doubtful(desk, stories, pair, u, worlds)
            return memo[k]
        for s in [*locked["episodes"][n]["snapshots"].values(), *locked["stress"].get(n, dict(snapshots={}))["snapshots"].values()]:
            if not s["rules"]:
                continue
            P, lesson = s["plan"], {int(j): v for j, v in s["rules"].items()}
            wrong = sum(truth[j] != v for j, v in lesson.items())
            grade = "stress" if s.get("grade") == "stress" else "right" if not wrong else "wrong" if wrong == len(lesson) else "mixed"
            meta = dict(episode=n, twin=ep["twin"], snapshot=s["id"], kinds=s["kinds"], grade=grade, slots=len(lesson), screened=s.get("screened", False))
            first, alive = P["first"], s["alive"]
            root = lambda u: reg[u.split(".")[0]]
            def doubt(got):
                return {root(u) for u in [r[0] for r in s["receipts"]] + [c[0] for c in got["R"]["challenges"]] if in_doubt(u, alive)}
            def one(route, reply, how="rank", pick=first["pick"], second_uid=None, share=1.0):
                got = base.play(desk, s, P["bank"], pick, reply, second_uid=second_uid)
                serve, why = policies(desk, s, got, doubt(got))
                asked = got["R"]["asked"]
                row = dict(meta, route=route, first=how, share=share, second=second_uid, extended=bool(pick) and first["extended"], serve=serve, refused_by_G=why,
                           endpoints=[dict(question=u, kind=kind(entry(u)), doubtful=in_doubt(u, alive)) for u, *_ in asked],
                           arms={a: dict({x: v[x] for x in v if x != "view"}, **{x: v["view"][x] for x in base.SHOW}) for a, v in got.items()})
                if pick and how == "rank":
                    d, a, b = desk.where[pick["uid"]] if pick["uid"] in desk.where else (pick["uid"], *stories(pick["uid"])[1])
                    row["on_true_links"] = L.solve([tuple(x) for x in gold["stories"][d]["edges"]], (a, b), L.table(pair, lesson, RULES))["answer"]
                    row["reading_changes_forecast"] = row["on_true_links"] != pick["expected"]
                runs.append(json.loads(json.dumps(row)))
                return got
            good = lambda u, stage=1: strict(entry(u))
            got = one("strict", good)
            z = first["pick"] and good(first["pick"]["uid"])
            if z not in (None, first["pick"] and first["pick"]["expected"]):                                     # the locked conditional choice is the one that was played
                held = P["second"][first["pick"]["uid"]].get(z, dict(rank=None, by_hash=None, pool=[]))
                asked = lambda a: got[a]["asked"][1][0] if len(got[a]["asked"]) > 1 else None
                if (asked("R"), asked("H")) != (held["rank"], held["by_hash"]):
                    raise SystemExit("The played question is not the locked one")
            if lite:
                continue
            one("raw reference", lambda u, stage: raw(entry(u)))
            one("input hold", lambda u, stage: None if in_doubt(u, alive) else good(u))
            if first["pick"]:
                if z not in (None, first["pick"]["expected"]):
                    for p in held["pool"]:
                        one("strict", good, "rank, any second", first["pick"], p["uid"], 1 / len(held["pool"]))
                one("strict", good, "hash", first["by_hash"])
                for f in first["eligible"]:
                    one("strict", good, "any first", f, None, 1 / len(first["eligible"]))
            # Wrong checkers: the first and the second reply each from the truth or from one false world. All combinations, no sampling. Then the four noise histories of 01.7.
            false = [None, *(i for i in range(len(W)) if i != true)]
            says = lambda u, i: good(u) if i is None else desk.find(u).ans[i]
            def cell(name, reply, **more):
                got = base.play(desk, s, P["bank"], first["pick"], reply)
                serve, _ = policies(desk, s, got, doubt(got))
                hist.append(dict(episode=n, twin=ep["twin"], snapshot=s["id"], grade=grade, clean="clean" in s["kinds"], name=name, **more, asked=len(got["R"]["asked"]), serve={a: v for a, v in serve.items() if a in ("N", "U", "V", "R", "E", "E+", "G", "R safe")},
                                 replies=[[None if x[2] is None else x[2] == good(x[0]), good(x[0]) is not None] for x in got["R"]["asked"]]))
            for i, j in product(false, false):
                cell("worlds", lambda u, stage, i=i, j=j: says(u, i if stage == 1 else j), first_from=i, second_from=j, built_from=[w for w in range(len(W)) if w != true and all(W[w][h] == v for h, v in lesson.items())])
            for a, b in product((0, 1), (0, 1)):
                cell("noise", lambda u, stage, a=a, b=b: (lambda t: base.wrong_term(u, t) if (a, b)[stage - 1] and t is not None else t)(good(u)), first_wrong=a, second_wrong=b)
    (folder / "runs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in runs))
    if not lite:
        (folder / "histories.jsonl").write_text("".join(json.dumps(r) + "\n" for r in hist))
    print("runs", len(runs), "histories", len(hist), round(time.time() - began, 1), "s")


if __name__ == "__main__":
    dict(lock=lock, score=score)[sys.argv[1]](*sys.argv[2:6])
