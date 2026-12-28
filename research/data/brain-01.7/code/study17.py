"""Lessons, locked questions, replies, scores. python -B study17.py lock|score [folder sealed]"""
from common17 import *
from collections import Counter, defaultdict

NOISE = 1 / 20


def snapshots(n, ep, desk, answer, truth):
    """Every attempted pair of receipts through the real gate, the menu story chosen again after a changed first receipt."""
    W, prior, menu = desk.W, ep["prior"], ep["menu"]
    B = bridge(ep["domains"], [desk.standard[u] for u in (prior, *menu)])
    F = lambda u, i: desk.standard[u].ans[i]
    choose = lambda a: B.rank(((prior, a),), menu, policy="trace")[0]
    true, tried, seen = W.index(tuple(truth)), [], {}

    def attempt(kind, first, pick, second, world=None):
        if first is None or pick and second is None:
            return tried.append(dict(kind=kind, world=world, receipts=None, note="no unique answer"))
        if not pick:
            return tried.append(dict(kind=kind, world=world, receipts=[[prior, first]], note="STOP"))
        r = [[prior, first], [pick, second]]
        rules, support, alive = gate(W, [(desk.standard[u], a) for u, a in r])
        s = B.state([tuple(x) for x in r])
        if (dict(s["rules"]), set(s["alive"])) != (rules, set(alive)):
            raise SystemExit("The two gates disagree")
        wrong = sum(truth[j] != v for j, v in rules.items())
        grade = "no admission" if not rules else "right" if not wrong else "wrong" if wrong == len(rules) else "mixed"          # evaluator only
        k = tie("snapshot", n, sorted(map(tuple, r)))[:12]
        tried.append(dict(kind=kind, world=world, receipts=r, id=k, rules=rules, grade=grade, conflict=not alive))
        seen.setdefault(k, dict(id=k, episode=n, receipts=r, rules=rules, support={j: sorted(v) for j, v in support.items()}, alive=sorted(alive), kinds=[]))["kinds"].append(kind)
    a = answer(prior)
    u = choose(a) if a in desk.standard[prior].ans else None
    attempt("clean", a, u, u and answer(u))
    for w in range(len(W)):
        if w != true:
            f = F(prior, w)
            v = choose(f) if f else None
            attempt("both false, one false world", f, v, v and F(v, w), w)
    for f in sorted(set(desk.standard[prior].ans) - {None, a}):
        v = choose(f)
        attempt("prior false", f, v, v and answer(v))
    if u:
        for f in sorted(set(desk.standard[u].ans) - {None, answer(u)}):
            attempt("menu story false", a, u, f)
    return tried, seen


def questions(desk, ep, snap):
    """The first question and every conditional second question, before any reply."""
    used = {u for u, _ in snap["receipts"]}
    bank, spent = sorted({*ep["menu"], *ep["unscreened"]} - used), {desk.standard[u].root for u in used}
    lesson = {int(j): v for j, v in snap["rules"].items()}
    rows, extended = desk.first(lesson, bank, spent)
    out = dict(bank=bank, first=dict(eligible=rows, extended=extended, pick=rows[0] if rows else None, by_hash=min(rows, key=lambda r: tie("first by hash", snap["id"], r["uid"])) if rows else None), second={}, spare={})
    for f in rows:
        q, then = desk.find(f["uid"]), {}
        for z in L.order if f in (out["first"]["pick"], out["first"]["by_hash"]) or not extended else ():
            if z != f["expected"] and surviving(desk.W, q, "TERM", z):
                pool, more = desk.again(q, z, bank, lesson, spent)
                then[z] = dict(pool=pool, extended=more, rank=pool[0]["uid"] if pool else None, by_hash=min(pool, key=lambda r: tie("second by hash", snap["id"], r["uid"]))["uid"] if pool else None)
        out["second"][f["uid"]] = then
    if rows:
        q = desk.find(rows[0]["uid"])
        for j in lesson:
            if j not in desk.exposes(q, lesson):
                more, ext = desk.first(lesson, [u for u in bank if desk.standard[u].root != q.root], spent, needs=j)
                out["spare"][j] = dict(eligible=more, extended=ext, pick=more[0]["uid"] if more else None)
    return out


def shown(desk, ep):
    """What a selector may see, for the input digest."""
    f = lambda d: [d.uid, d.root, d.ans, [sorted(s) for s in d.slots]]
    return dict(worlds=desk.W, standard={u: f(d) for u, d in desk.standard.items()}, other={u: {x: f(d) for x, d in m.items()} for u, m in desk.more.items()}, where=desk.where, searched=ep.get("searched", {}))


def lock(folder=HERE, sealed=BASE / "sealed", check=True):
    if (folder / "locked.json").exists():
        raise SystemExit("Already locked")
    stories, reg, answers, gold = view_of(folder), load(folder / "registry.json"), load(sealed / "answers.json"), load(sealed / "gold.json")
    ask = lambda u: answers[u].get("{},{}".format(*stories(u)[1]))
    out, began = {}, time.time()
    for ep in load(folder / "episodes.json"):
        n = ep["episode"]
        desk = desk_of(ep, stories, reg)
        tried, S = snapshots(n, ep, desk, ask, gold["truth"][n])
        for s in S.values():
            if s["rules"]:
                s["plan"] = questions(desk, ep, s)
        out[n] = dict(pair=ep["pair"], twin=ep["twin"], domains=ep["domains"], prior=ep["prior"], menu=ep["menu"], unscreened=ep["unscreened"], attempts=tried, snapshots=S, seen=shown(desk, ep))
        out[n]["selector_input"] = digest(out[n]["seen"])
    body = json.loads(json.dumps(out))
    save(folder / "locked.json", dict(episodes=body, digest=digest(body), seconds=round(time.time() - began, 1)))
    for n, e in body.items():
        g = Counter(s["grade"] for s in e["attempts"] if "grade" in s)
        m = [s for s in e["snapshots"].values() if s["rules"]]
        print(n, e["pair"], dict(g), "distinct with rules", len(m), "first: standard", sum(bool(s["plan"]["first"]["pick"]) and not s["plan"]["first"]["extended"] for s in m), "extension", sum(bool(s["plan"]["first"]["pick"]) and s["plan"]["first"]["extended"] for s in m), "stop", sum(not s["plan"]["first"]["pick"] for s in m))
    print("lock", round(time.time() - began, 1), "s")


# Evaluator side ----------------------------------------------------------------
def wrong_term(uid, true):
    """The prelocked false term of one question inside the legal alphabet."""
    i, n = L.order.index(true), len(L.order)
    return L.order[(i + 1 + int(tie("false term", uid), 16) % (n - 1)) % n]


def checkers(desk, truth_of):
    """(name, weight, reply function). The four 5 % histories and every common false world."""
    flip = lambda u, bad: (lambda t: wrong_term(u, t) if bad and t is not None else t)(truth_of(u))
    out = [("truthful", 1.0, lambda u, s: truth_of(u))]
    for a in (0, 1):
        for b in (0, 1):
            out.append((f"noise {a}{b}", (NOISE if a else 1 - NOISE) * (NOISE if b else 1 - NOISE), lambda u, s, a=a, b=b: flip(u, (a, b)[s - 1])))
    for i in range(len(desk.W)):
        out.append((f"false world {i}", None, lambda u, s, i=i: desk.find(u).ans[i]))
    return out


SHOW = ("status", "lesson", "kept", "candidate", "served", "flags", "alive", "branches", "preview", "support")


def score(folder=HERE, sealed=BASE / "sealed"):
    locked = load(folder / "locked.json")
    if digest(locked["episodes"]) != locked["digest"] or (folder / "runs.jsonl").exists():
        raise SystemExit("The lock changed or was scored already")
    stories, reg, answers, gold = view_of(folder), load(folder / "registry.json"), load(sealed / "answers.json"), load(sealed / "gold.json")
    sib = defaultdict(list)
    for s in load(folder / "siblings.json"):
        sib[s["episode"]].append(s["id"])
    tables, runs, calls = [], [], Counter()
    for ep in load(folder / "episodes.json"):
        n, truth = ep["episode"], gold["truth"][ep["episode"]]
        E = locked["episodes"][n]
        desk, pair, base = desk_of(ep, stories, reg), tuple(ep["pair"]), L.partial(ep["pair"])
        true = desk.W.index(tuple(truth))
        # Every sibling under every rule set this episode can ever serve. Arms look answers up, nothing is learned between siblings.
        sets = [dict((j, v) for j, v in enumerate(w) if v is not None) for w in product(*[(None, *d) for d in ep["domains"]])]
        for u in sorted(sib[n]):
            e, q, _ = stories(u)
            touched = Watch(base, {k for s in pair for k in L.slots[s]})
            first = L.solve(e, q, touched)
            for r in sets:
                z = L.solve(e, q, L.table(pair, r, base))
                if not touched.hit and z != first:
                    raise SystemExit("Incremental and full decisions differ")
                tables.append(dict(episode=n, case=u, rules=key(r), answer=z["answer"], status=z["status"], cost=z["cost"], untouched=not touched.hit))
        for u in desk.standard:
            desk.extra(u) if u != ep["prior"] else None
        def truth_of(u):
            d, a, b = desk.where[u] if u in desk.where else (u, *stories(u)[1])
            return answers[d].get(f"{a},{b}")
        for k, s in E["snapshots"].items():
            if not s["rules"]:
                continue
            P, lesson = s["plan"], {int(j): v for j, v in s["rules"].items()}
            wrong = sum(truth[j] != v for j, v in lesson.items())
            meta = dict(episode=n, twin=ep["twin"], snapshot=k, kinds=s["kinds"], grade="right" if not wrong else "wrong" if wrong == len(lesson) else "mixed", slots=len(lesson))
            first = P["first"]
            def one(name, weight, reply, how, pick, second_uid=None, share=1.0):
                got = play(desk, s, P["bank"], pick, reply, second_uid=second_uid)
                f = pick and desk.find(pick["uid"])
                row = dict(meta, checker=name, weight=weight, first=how, share=share, second=second_uid, extended=bool(pick) and first["extended"],
                           arms={a: dict({x: v[x] for x in v if x != "view"}, **{x: v["view"][x] for x in SHOW}) for a, v in got.items()})
                if pick and name == "truthful":                         # was a true reply contradicted by the lesson itself or by a misread link?
                    d, a, b = desk.where[pick["uid"]] if pick["uid"] in desk.where else (pick["uid"], *stories(pick["uid"])[1])
                    clean = L.solve([tuple(x) for x in gold["stories"][d]["edges"]], (a, b), L.table(pair, lesson, RULES))["answer"]
                    row["on_true_links"] = clean
                    row["reading_changes_forecast"] = clean != pick["expected"]
                calls[name] += len(got["R"]["asked"])
                runs.append(json.loads(json.dumps(row)))
                return got
            for name, weight, reply in checkers(desk, truth_of):
                if name == f"false world {true}":
                    continue
                got = one(name, weight, reply, "rank", first["pick"])
                if name == "truthful" and first["pick"]:
                    z = truth_of(first["pick"]["uid"])
                    if z not in (None, first["pick"]["expected"]):      # the locked conditional choice is the one that was played
                        lockd = P["second"][first["pick"]["uid"]].get(z, dict(rank=None, by_hash=None, pool=[]))
                        asked = lambda a: got[a]["asked"][1][0] if len(got[a]["asked"]) > 1 else None
                        if (asked("R"), asked("H")) != (lockd["rank"], lockd["by_hash"]):
                            raise SystemExit("The played question is not the locked one")
                        for p in lockd["pool"]:
                            one(name, weight, reply, "rank, any second", first["pick"], p["uid"], 1 / len(lockd["pool"]))
                    one(name, weight, reply, "hash", first["by_hash"])
                    for f in first["eligible"]:
                        one(name, weight, reply, "any first", f, None, 1 / len(first["eligible"]))
    (folder / "tables.jsonl").write_text("".join(json.dumps(r) + "\n" for r in tables))
    (folder / "runs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in runs))
    print("tables", len(tables), "runs", len(runs), "replies used by R", dict(calls))


class Watch(dict):
    """A rule table that notes whether a key of the lesson's slots was ever asked for. If not, no lesson can change the decision."""

    def __init__(self, table, keys):
        super().__init__(table)
        self.keys_, self.hit = keys, False

    def get(self, k, default=None):
        self.hit |= k in self.keys_
        return dict.get(self, k, default)


if __name__ == "__main__":
    a = [Path(x) for x in sys.argv[2:4]]
    dict(lock=lock, score=score)[sys.argv[1]](*a)
