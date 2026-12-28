"""Checks this folder and recomputes the headline number of every study from its rows.

    python check_data.py              digests, JSON, fields, headline numbers (about half a minute)
    python check_data.py --files      only digests, JSON and fields
    python check_data.py --numbers    only the headline numbers

Python 3.10 or later, standard library only, no network. Changes nothing. The exit code is 1 if anything fails.
The numbers are computed here from the rows and compared with the published records. They are not read from result files.
"""
import gzip
import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from math import ceil, floor
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "brain-01.7" / "code"))
import mini_kin

FAILED = []


def content(name):
    raw = (HERE / name).read_bytes()
    return gzip.decompress(raw) if name.endswith(".gz") else raw


def rows(name):
    return [json.loads(line) for line in content(name).decode("utf-8").splitlines()]


def table(name):
    return json.loads(content(name))


def expect(what, got, published):
    good = got == published
    if not good:
        FAILED.append(what)
    print(f"  {'ok  ' if good else 'FAIL'} {what}: {got}" + ("" if good else f", published {published}"), flush=True)


# ---------------------------------------------------------------- files

def files():
    print("Files")
    listed = {}
    for line in (HERE / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        listed[name] = digest
    skip = lambda p: {"__pycache__", ".git"} & set(p.relative_to(HERE).parts)
    here = {p.relative_to(HERE).as_posix() for p in HERE.rglob("*") if p.is_file() and not skip(p)} - {"SHA256SUMS"}
    expect("files missing or not listed in SHA256SUMS", sorted(here ^ set(listed)), [])
    expect("files with another digest", sorted(n for n in here & set(listed) if hashlib.sha256((HERE / n).read_bytes()).hexdigest() != listed[n]), [])
    parts = re.split(r"(?m)^## ", (HERE / "FIELDS.md").read_text(encoding="utf-8"))
    known = {p.split("\n", 1)[0].strip(): set(re.findall(r"`([^`\n]+)`", p)) for p in parts}
    count, broken, unknown, uneven = 0, [], set(), []
    for name in sorted(n for n in here if ".json" in n):
        study = name.split("/")[0]
        try:
            if ".jsonl" in name:
                got = rows(name)
                count += len(got)
                keys = [set(r) for r in got]
                unknown |= {f"{study}: {k}" for k in set().union(*keys) if k not in known.get(study, set()) and k not in known["Common terms"]}
                if not set.intersection(*keys):
                    uneven.append(name)
            else:
                table(name)
        except (ValueError, OSError) as error:
            broken.append(f"{name}: {type(error).__name__}")
    expect("files that are not valid JSON", broken, [])
    expect("row files without one field shared by all rows", uneven, [])
    expect("row fields that FIELDS.md does not explain", sorted(unknown), [])
    print(f"  {len(here)} files, {count} rows read")


# ---------------------------------------------------------------- a small world: labels, inverses, solver

V = table("vocabulary-aliases.json")
WORDS = {w: tuple(x) for w, x in V["words"].items()}
WORD_OF = {x: w for w, x in WORDS.items()}
RULES = {tuple(k.split("+")): v for k, v in V["rules"].items()}
SOLVE = mini_kin.make(WORDS, WORD_OF)
number = lambda person: int(person[1:])


def inverse(link, sexes):
    a, b, w = link
    return b, a, WORD_OF[V["inverse"][WORDS[w][0]], sexes[a]]


def after_replies(links, replies):
    """The links of a story after checked replies {claim: True or False}. NO removes the claim, YES keeps or adds it."""
    yes = [claim for claim, r in replies.items() if r]
    places = {e[:2] for claim in yes for e in claim}
    gone = {e for claim, r in replies.items() if not r for e in claim}
    return {e for e in links if e not in gone and e[:2] not in places} | {e for claim in yes for e in claim}


def grade(reference, answer):
    if reference is None:
        return "quiet" if answer is None else "accepted"
    return "open" if answer is None else "right" if answer == reference else "wrong"


def net(items):
    """Right answers gained minus right answers lost."""
    return sum((r["after"] == r["reference"]) - (r["before"] == r["reference"]) for r in items if r["reference"] is not None)


# ---------------------------------------------------------------- one function per study

def brain_011():
    print("Brain 01.1")
    true = {r["story"]: ({(number(a), w, number(b)) for a, w, b in r["value"]["edges"]}, r["value"]["target"]) for r in rows("brain-01.1/fg-true-relations.jsonl.gz")}
    right, flagged_false, flagged_true, false = Counter(), 0, 0, 0
    for r in rows("brain-01.1/fg-scored.jsonl.gz"):
        links, target = true[r["id"]]
        for arm, x in r["arms"].items():
            right[arm] += x["answer"][0] == target
        read = {tuple(e) for e in r["arms"]["C"]["rel"]}
        flagged = read - {tuple(e) for e in r["arms"]["G-down"]["rel"]}
        flagged_false += len(flagged - links)
        flagged_true += len(flagged & links)
        false += len(read - links)
    expect("right answers of 900: no memory, contrast rule F, rereading G", [right["C"], right["F"], right["G"]], [846, 846, 846])
    expect("a missing or incompatible inverse as an error flag: precision and recall in %", [round(100 * flagged_false / (flagged_false + flagged_true)), round(100 * flagged_false / false)], [75, 65])


def stories(study):
    out = {}
    for r in rows(f"{study}/stories.jsonl.gz"):
        out[r["story"]] = dict(question=tuple(map(number, r["question"])), sexes=[p["gender"] for p in r["people"]])
    for r in rows(f"{study}/readings.jsonl.gz"):
        out[r["id"]]["links"] = {tuple(e) for e in r["edges"]}
        out[r["id"]]["reader_answer"] = r["status"][0]
    return out


def brain_012():
    print("Brain 01.2T, every answer solved again from links and replies")
    S = stories("brain-01.2T")
    target = {r["story"]: r["value"]["target"] for r in rows("brain-01.2T/true-relations.jsonl.gz")}
    solve = lambda s, replies: SOLVE(sorted(after_replies(s["links"], replies)), *s["question"], RULES)["answer"]
    base = {i: solve(s, {}) for i, s in S.items()}
    expect("stories where this solver differs from the study's solver", sum(base[i] != s["reader_answer"] for i, s in S.items()), 0)
    asked = defaultdict(lambda: defaultdict(dict))
    for r in rows("brain-01.2T/replies.jsonl.gz"):
        asked[r["arm"]][r["story"]][frozenset(map(tuple, r["group"]))] = r["reply"]
    got = [sum(base[i] == target[i] for i in S)]
    for arm in ("H", "T"):
        end = dict(base, **{i: solve(S[i], replies) for i, replies in asked[arm].items()})
        got.append(sum(end[i] == target[i] for i in S))
    expect("right answers of 400: no question, suspicion H, decision trace T", got, [371, 382, 393])


def brain_013():
    print("Brain 01.3, every answer solved again from links and replies")
    S = stories("brain-01.3")
    target = {r["story"]: r["value"]["answers"][0] for r in rows("brain-01.3/hidden-questions.jsonl.gz")}
    claims = {r["claim"]: frozenset(map(tuple, r["links"])) for r in rows("brain-01.3/claims.jsonl.gz")}

    def solve(s, replies):
        links = after_replies(s["links"], replies)
        answer = SOLVE(sorted(links), *s["question"], RULES)["answer"]
        if answer is None:                                       # free rule of this study: fill reverse links that are missing and not refuted
            have, refuted = {e[:2] for e in links}, {e for claim, r in replies.items() if not r for e in claim}
            more = {f for e in links if (f := inverse(e, s["sexes"]))[:2] not in have and inverse(f, s["sexes"]) == e and f not in refuted}
            if more:
                answer = SOLVE(sorted(links | more), *s["question"], RULES)["answer"]
        return answer

    base = {i: solve(s, {}) for i, s in S.items()}
    logs = defaultdict(lambda: defaultdict(dict))
    for r in rows("brain-01.3/replies.jsonl.gz"):
        if r["error_rate"] == 0.05 and r["arm"] in ("H", "T", "W") and r["end"] <= 25 and r["applied"] is not None:
            logs[r["arm"], r["replica"]][r["story"]][claims[r["uid"]]] = r["applied"]
    right = defaultdict(list)
    for (arm, _), log in logs.items():
        end = dict(base, **{i: solve(S[i], replies) for i, replies in log.items()})
        right[arm].append(sum(end[i] == target[i] for i in S))
    expect("right answers of 400, 25 checks per 200 stories, 5 % false replies: none, H, T, W",
           [sum(base[i] == target[i] for i in S)] + [round(sum(right[a]) / len(right[a]), 1) for a in "HTW"], [374, 378.6, 387.1, 388.4])


def brain_014():
    print("Brain 01.4")
    X = [r for r in rows("brain-01.4/scores.jsonl.gz")]
    pick = lambda arm, condition: [r for r in X if r["arm"] == arm and r["condition"] == condition]
    T = pick("trace", "warm-clean")
    gained = sum(r["reference"] is not None and r["before"] != r["reference"] == r["after"] for r in T)
    expect("one question, then new families: gained, net", [gained, net(T)], [41, 40])
    expect("net without a question, with rules removed again, with every hidden rule known",
           [net(pick("none", "warm-clean")), net(r for r in X if r["condition"] == "warm-clean/rules removed on a copy"), net(pick("full rules", "ceiling"))], [0, 0, 58])


def brain_015():
    print("Brain 01.5")
    L = rows("brain-01.5/lifecycle-repair.jsonl.gz")
    expect("learned rules alive after their source is withdrawn: before, old code, repaired code",
           [sum(r["live_before"] for r in L), sum(r["old_code"]["live_after"] for r in L), sum(r["live_after_withdrawal"] for r in L)], [16, 16, 0])
    X = rows("brain-01.5/scores.jsonl.gz")
    expect("net gain on new families, one question", net(r for r in X if r["arm"] == "trace" and r["condition"] == "accept"), 38)
    total, n = Counter(), 0
    for r in rows("brain-01.5/clashes.jsonl.gz"):
        if r["clash"] and r["track"] == "natural":
            n += 1
            for o in r["outcomes"]:
                if o["checker"] == "right":                       # a deferred case keeps the old answer
                    total[o["policy"]] += o.get("right", 0) + o.get("deferred", 0) * (r["old"] == r["reference"])
    expect("a rule contradicts an old answer: cases, right with keep, accept, ask else keep", [n] + [round(total[p], 1) for p in ("keep", "accept", "alert_first")], [25, 13.0, 11.0, 18.5])


def brain_016():
    print("Brain 01.6")
    X = rows("brain-01.6/snapshot-outcomes.jsonl.gz")
    stress = {r["snapshot"] for r in X if "both, adaptive" in r["kinds"] and r["grade"] in ("wrong", "mixed")}
    S = [r for r in rows("brain-01.6/scores.jsonl.gz") if r["condition"] in stress and r["arm"] == "accept"]
    level = lambda field: sum({"right": 1, "wrong": -1, "accepted": -1}.get(grade(r["reference"], r[field]), 0) for r in S)
    asked = sum(r["net"] for r in X if r["snapshot"] in stress and r["arm"] == "rule: joint" and r["readout"] == "accept" and r["checker"] == "right")
    expect("14 false lessons, right minus wrong: not learned, learned unchecked, one question", [len(stress), level("before"), level("after"), round(asked)], [14, 86, 22, 61])


def lesson_scores(study):
    out = Counter()
    for r in rows(f"{study}/rows/scores.jsonl.gz"):
        out[r["lesson_grade"], r["arm"], r["outcome"]] += 1
    return out


def brain_017():
    print("Brain 01.7")
    n = lesson_scores("brain-01.7")
    expect("mixed lessons, right and wrong: relearning R, both observations without replacement V",
           [n["mixed", a, g] for a in "RV" for g in ("right", "wrong")], [274, 41, 234, 39])


def brain_018():
    print("Brain 01.8")
    n = lesson_scores("brain-01.8")
    expect("two wrong slots, wrong answers served: unchecked U, E+, R", [n["stress", a, "wrong"] for a in ("U/A", "E+/A", "R/A")], [164, 70, 6])
    expect("mixed lessons, wrong answers served: U, E+, R", [n["mixed", a, "wrong"] for a in ("U/A", "E+/A", "R/A")], [83, 73, 73])


def brain_019():
    print("Brain 01.9, primary route")
    folder, gold = "brain-01.9/data", table("brain-01.9/data/evaluator/gold.json.gz")["stories"]
    served, histories = defaultdict(list), []
    for k in range(4):
        for r in rows(f"{folder}/tables-21101.{k}.jsonl.gz"):
            g = grade(gold[r["case"]]["answer"], r["by"]["B"])
            served[r["episode"], r["rules"]].append((g == "right") - (g in ("wrong", "accepted")))
        histories += rows(f"{folder}/histories-21101-B.{k}.jsonl.gz")
    first = {}
    for h in histories:                                           # the first mixed history of every episode, in an order fixed before the run
        if h["panel"] == "challenge" and h.get("stratum") in ("mixed", "two wrong"):
            key, rank = (h["episode"], h["stratum"]), (min(h["tiers"]) if h["stratum"] == "two wrong" else 0, h["order"])
            if key not in first or rank < first[key][0]:
                first[key] = rank, h
    use = lambda h, arm: sum(p * sum(served[h["episode"], rules]) / 48 for rules, p in h["conditions"]["truthful"][arm].items())
    mean = lambda x: sum(x) / len(x)

    def pairs(stratum, value):
        by = defaultdict(list)
        for (_, s), (_, h) in first.items():
            if s == stratum:
                by[h["twin"], h["episode"]].append(value(h))
        twins = defaultdict(list)
        for (t, _), v in by.items():
            twins[t].append(mean(v))
        return [round(mean(twins[t]), 12) for t in sorted(twins)]

    def contrast(stratum, a, b):
        x = pairs(stratum, lambda h: use(h, a) - use(h, b))
        rng = random.Random(f"brain-019/bootstrap/{len(x)}")
        draws = sorted(mean([x[i] for i in rng.choices(range(len(x)), k=len(x))]) for _ in range(10000)) if any(x) else [0.0]
        return [len(x), round(mean(x), 3), round(draws[floor(.025 * len(draws))], 3), round(draws[ceil(.975 * len(draws)) - 1], 3)]

    expect("targeted against random third question: pairs, mean, 95 % interval", contrast("mixed", "F3", "UNI"), [11, 0.0, 0.0, 0.0])
    expect("mixed lessons where a third question was possible, of all", [sum(h["counts"]["truthful"].get("third", 0) > 0 for (_, s), (_, h) in first.items() if s == "mixed"), sum(s == "mixed" for _, s in first)], [2, 17])
    expect("E+ against R, one wrong slot", contrast("mixed", "E+-matched", "R-matched"), [11, 0.117, 0.057, 0.18])
    expect("E+ against R, two wrong slots", contrast("two wrong", "E+-matched", "R-matched"), [7, -0.086, -0.15, -0.031])


def main():
    if "--numbers" not in sys.argv:
        files()
    if "--files" not in sys.argv:
        for study in (brain_011, brain_012, brain_013, brain_014, brain_015, brain_016, brain_017, brain_018, brain_019):
            study()
    print("ALL CHECKS PASSED" if not FAILED else f"{len(FAILED)} CHECKS FAILED")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
