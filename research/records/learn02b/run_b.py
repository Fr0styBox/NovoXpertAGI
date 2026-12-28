"""LEARN02-B: every arm on every episode, natural menus, and the ordered stream. Plain Python lists, no journal, no torch.

  python -B run_b.py [--design] panel | menus | stream | report

journal_b.py repeats the state-aware arm on the application's journal in separate processes.
"""
import argparse, sys
from collections import Counter, defaultdict
from statistics import mean
from policy import *
from learn import Bank, Checker, change, decide, outcome
from panel import HERE_B, MENU, OTHER, check, folder
from read_b import ARMS, TAGS_B

GOLD_TAG = "gold"
SHOWN = ("zero", "state", "narrow", "freq", "blind", "random", "freq_native", "told")
KINDS = ("need", "scope", "reverse", "noneed", "trap")


class Desk:
    """The evaluator. It holds everything; the policy gets only what `view` hands out."""
    def __init__(self, design, tag=GOLD_TAG):
        self.root = folder(design)
        self.stories, self.gold, self.panel = (load(self.root / "data" / f) for f in ("stories.json", "gold.json", "panel.json"))
        self.checker = Checker(load(self.root / "data/checker.json"))
        self.rules = [[*p, next(iter(r))] for p, r in sorted(full_table().items())]
        self.words = sorted({w for r in self.rules for w in r})
        self.read = {i: g["relations"] for i, g in self.gold.items()} if tag == GOLD_TAG else load(self.root / "readings" / (tag + ".json"))["readings"]

    def table(self, rule, extra=None):
        t = {(a, b): {r: "rule"} for a, b, r in self.rules if [a, b] != self.panel["rules"][rule]["pair"]}
        return {**t, tuple(extra[:2]): {extra[2]: "lesson"}} if extra else t

    def story(self, i, alias=None):
        s = self.stories[i]
        return dict(id=alias or i, scope=s["scope"], relations=self.read[i], question=s["question"])

    def view(self, rule, evidence, menu, budget=1, task=None):
        """The policy's whole input. menu: [(alias, story)]. Evidence: stories whose answers are already known."""
        seen = [dict(self.story(i), id=None, answer=self.checker.story(i)) for i in evidence]
        return dict(scope=SCOPE, table=self.table(rule), words=self.words, budget=budget, observations=seen,
                    menu=[self.story(i, alias) for alias, i in menu], **({"task": dict(self.story(task), id=None)} if task else {}))

    def answers(self, rule, taught):
        """Every target of a rule, asked in its own scope. A lesson lives in the scope where it was learned."""
        return {i: decide(edges_of(self.read[i]), self.table(rule, taught if self.stories[i]["scope"] == SCOPE else None), self.stories[i]["question"])
                for i in self.panel["rules"][rule]["targets"]}


def full_table():
    import prepare
    K, _ = nt3()
    return {p: {r: "rule"} for p, r in prepare.background(K)[2].items()}


def matrix(desk, before, after):
    """Counts of (group, state before, state after). Every assigned target is counted."""
    out = Counter()
    for i in before:
        g = desk.gold[i]
        out[g["group"], outcome(before[i], g["target"] if g["group"] != "scope" else None), outcome(after[i], g["target"] if g["group"] != "scope" else None)] += 1
    return out


def summary(m):
    """From a transition matrix: gains and losses on supported targets, and errors."""
    supported = {k: v for k, v in m.items() if k[0] in ("need", "reverse", "noneed")}
    gained = sum(v for (g, b, a), v in supported.items() if a == "correct" != b)
    lost = sum(v for (g, b, a), v in supported.items() if b == "correct" != a)
    wrong = sum(v for (g, b, a), v in m.items() if a == "wrong" != b)
    accepted = sum(v for (g, b, a), v in m.items() if a != "abstained")
    return dict(gained=gained, lost=lost, net=gained - lost, newly_wrong=wrong, wrong_after=sum(v for (g, b, a), v in m.items() if a == "wrong"), accepted_after=accepted,
                unsupported_answered=sum(v for (g, b, a), v in m.items() if g in ("trap", "scope") and a != "abstained"),
                unsupported=sum(v for (g, b, a), v in m.items() if g in ("trap", "scope")))


def panel_run(design, tag):
    desk = Desk(design, tag)
    rows, unseen = [], {}
    for n, e in enumerate(desk.panel["episodes"]):
        r = e["rule"]
        by_alias = dict(e["menu"])
        view = desk.view(r, e["evidence"], e["menu"])
        legal = [i for _, i in e["menu"] if desk.stories[i]["scope"] == SCOPE]

        def result(donor):
            """What the graph would hold after this question. The policy never sees these replays."""
            key = (r, tuple(e["evidence"]), donor)
            if key not in unseen:
                got = lesson(desk.view(r, [*e["evidence"], *([donor] if donor else [])], []))
                unseen[key] = got, matrix(desk, desk.answers(r, None), desk.answers(r, got))
            return unseen[key]
        said = choose(view)
        picks = {"zero": None, "state": by_alias.get(said["donor"]), "narrow": by_alias.get(choose(view, score=narrowing)["donor"]), "freq": by_alias.get(choose_frequent(view)),
                 "blind": by_alias.get(choose(view, use_evidence=False)["donor"])}
        row = dict(rule=r, kind=e["kind"], side=e["side"], turn=e["turn"], wants=e["wants"], why=said["why"], scores=sorted(said["scores"].values()),
                   picks=picks, arms={})
        truth = desk.panel["rules"][r]["truth"]
        kind = lambda l: "none" if not l else "right" if l == truth else "wrong"
        for arm, donor in picks.items():
            got, m = result(donor)
            row["arms"][arm] = dict(lesson=kind(got), asked=int(donor is not None), **summary(m), matrix=pack(m))
        replays = [result(i) for i in legal]                # random: the exact mean over the legal questions
        row["arms"]["random"] = dict(asked=1, right=mean(kind(l) == "right" for l, _ in replays), wrong=mean(kind(l) == "wrong" for l, _ in replays),
                                     **{k: mean(summary(m)[k] for _, m in replays) for k in ("gained", "lost", "net", "newly_wrong")})
        first = view["menu"][0]                             # LEARN01's own rule: ask the first donor about its most frequent unknown pair
        pair = frequent_pair(first, view["table"], near([*view["menu"], *view["observations"]], view["table"])) if first["scope"] == SCOPE else None
        heard = desk.checker.pair(by_alias[first["id"]], pair) if pair else None
        taught = [*pair, heard] if heard else None
        row["arms"]["freq_native"] = dict(lesson=kind(taught), asked=int(bool(pair)), **summary(matrix(desk, desk.answers(r, None), desk.answers(r, taught))))
        row["arms"]["told"] = dict(lesson="right", asked=0, **summary(matrix(desk, desk.answers(r, None), desk.answers(r, truth))))
        rows.append(row)
    exact = [i for i in desk.stories if {tuple(x) for x in desk.read[i]} == {tuple(x) for x in desk.gold[i]["relations"]}]
    return dict(rows=rows, exact=len(exact), stories=len(desk.stories), misread=sorted(set(desk.stories) - set(exact)),
                useful={f"{e['rule']}{e['side']}": bool(lesson(desk.view(e["rule"], [*e["evidence"], e["wants"]], []))) for e in desk.panel["episodes"] if e["wants"]})


def pack(m):
    return {" ".join(k): v for k, v in sorted(m.items())}


class Recorder(dict):
    """A rule table that notes which pairs a derivation looks at. A lesson about any other pair changes nothing."""
    def __contains__(self, key):
        self.seen.add(key)
        return super().__contains__(key)


def natural(design):
    data = load(folder(design) / "data/menus.json")
    everything, out = full_table(), {}
    words = sorted({w for p, r in everything.items() for w in (*p, *r)})
    chains = [(edges_of(e), t) for e, t in data["bank"]["chains"]]
    for rule, kinds in data["stories"].items():
        pair = tuple(rule.split("+"))
        table, truth = {p: r for p, r in everything.items() if p != pair}, [*pair, *everything[pair]]
        looked, before = [], []
        for e, _ in chains:
            t = Recorder(table)
            t.seen = set()
            before.append(decide(e, t, ("0", str(len(e) // 2))))
            looked.append(t.seen)
        known, worth = {}, {}

        def value(l):
            """(gained, lost, newly wrong) of one admitted rule on chains of other families."""
            if l is None:
                return 0, 0, 0
            if tuple(l) not in worth:
                t, c = {**table, tuple(l[:2]): {l[2]: "lesson"}}, Counter()
                for (e, y), b, s in zip(chains, before, looked):
                    if tuple(l[:2]) in s:
                        c[change(b, decide(e, t, ("0", str(len(e) // 2))), y)] += 1
                worth[tuple(l)] = c["gained"], c["lost"] + c["lost and wrong"], c["new wrong"] + c["lost and wrong"]
            return worth[tuple(l)]
        out[rule] = dict(told=value(truth))
        for kind, stories in kinds.items():
            episodes, tally = len(stories) // (MENU + 1), defaultdict(list)
            for n in range(episodes):
                block = stories[n * (MENU + 1):(n + 1) * (MENU + 1)]
                seen = dict(scope=SCOPE, id=None, **{k: block[0][k] for k in ("relations", "question", "answer")})
                menu = [dict(scope=SCOPE, id=f"{k}", relations=s["relations"], question=s["question"]) for k, s in enumerate(block[1:])]
                view = dict(scope=SCOPE, table=table, words=words, budget=1, observations=[seen], menu=menu)
                picks = dict(zero=None, state=choose(view)["donor"], narrow=choose(view, score=narrowing)["donor"], freq=choose_frequent(view), blind=choose(view, use_evidence=False)["donor"])
                after = lambda d: lesson(dict(view, menu=[], observations=[seen, dict(scope=SCOPE, id=None, **{k: block[1 + int(d)][k] for k in ("relations", "question", "answer")})] if d is not None else [seen]))
                each = {d["id"]: after(d["id"]) for d in menu}
                net = lambda l: value(l)[0] - value(l)[1] - value(l)[2]
                grade = lambda l: (net(l), l == truth, l is not None and l != truth, value(l)[2])
                first = block[1]                            # LEARN01's own question about a pair, to the first donor, stored at once
                p = frequent_pair(menu[0], table, near([*menu, seen], table))
                heard = Checker({"d": first}).pair("d", p) if p else None
                tally["freq_native"].append((*grade([*p, heard] if heard else None), int(bool(p))))
                for arm, d in picks.items():
                    tally[arm].append((*grade(each.get(d)), int(d is not None)))
                tally["random"].append((*(mean(x) for x in zip(*(grade(l) for l in each.values()))), 1))
                tally["best"].append((*max(grade(l) for l in each.values()), 1))
                tally["matters"].append((len({tuple(l) if l else None for l in each.values()}) > 1,))
            out[rule][kind] = dict(episodes=episodes, choice_matters=round(mean(x[0] for x in tally.pop("matters")), 3) if episodes else None,
                                   arms={a: dict(zip(("net", "right", "wrong", "newly_wrong", "asked"), (round(mean(x), 4) for x in zip(*v)))) for a, v in tally.items()})
        print(rule, {k: (v["episodes"], v["choice_matters"], {a: (x["net"], x["right"], x["wrong"]) for a, x in v["arms"].items()}) for k, v in out[rule].items() if k != "told"}, flush=True)
    return out


def stream(design, tag, limit=3):
    """The same 14 tasks twice: memory carried on, and memory emptied after every task. The menu is always the rule's own donors."""
    desk, out = Desk(design, tag), {}
    for r, q in enumerate(desk.panel["rules"]):
        s = q["stories"]
        donors = [*dict.fromkeys(i for k in ("E1", "E2", "A", "B", "D", "A2") for i in s.get(k, []))]
        menu = [(f"m{n}", i) for n, i in enumerate(sorted(donors))]
        for mode, score in (("carried", narrowing), ("reset", narrowing), ("carried, separation", separation), ("reset, separation", separation), ("told", None), ("never", None)):
            heard, taught, log = [], None, []
            for i in q["targets"]:
                if mode.startswith("reset"):
                    heard, taught = [], None
                if mode == "told":
                    taught = q["truth"]
                own, asked = desk.stories[i]["scope"], 0
                look = lambda: decide(edges_of(desk.read[i]), desk.table(r, taught if own == SCOPE else None), desk.stories[i]["question"])
                got = look()
                while score and got[0] == "missing" and asked < limit and own == SCOPE:
                    view = desk.view(r, heard, [m for m in menu if m[1] not in heard], limit - asked, i)
                    pick = choose(view, score=score)
                    if pick["do"] == "stop":
                        break
                    heard.append(dict(menu)[pick["donor"]])
                    asked += 1
                    if new := lesson(desk.view(r, heard, [])):
                        taught = new
                        got = look()
                        break
                g = desk.gold[i]
                log.append((g["group"], asked, outcome(got, None if g["group"] == "scope" else g["target"]), len(heard)))
            total = lambda n: dict(requests=sum(x[1] for x in log[:n]), **Counter(x[2] for x in log[:n]))
            out.setdefault(name(q["pair"]), {})[mode] = dict(total(len(log)), lesson=taught, requests_on_unsupported=sum(x[1] for x in log if x[0] == "trap"),
                                                             prefix=[total(n) for n in range(1, len(log) + 1)], groups=[x[0] for x in log])
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--design", action="store_true")
    p.add_argument("what", choices=("panel", "menus", "stream"))
    a = p.parse_args()
    check(a.design)
    root = folder(a.design)
    tags = [GOLD_TAG, *(f.stem for f in sorted((root / "readings").glob("*.json")))] if (root / "readings").exists() else [GOLD_TAG]
    with lock("learn02b " + a.what, not a.design):
        if a.what == "menus":
            save(root / "menus-result.json", natural(a.design))
        for tag in tags if a.what != "menus" else ():
            if a.what == "stream" and tag not in (GOLD_TAG, SERVED):
                continue
            file = root / a.what / (tag + ".json")
            if not file.exists():
                save(file, dict(panel=panel_run, stream=stream)[a.what](a.design, tag))
                print(tag, "done", flush=True)


if __name__ == "__main__":
    sys.exit(main())
