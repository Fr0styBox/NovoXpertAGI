import json
p1, p3 = json.load(open("p1.json")), json.load(open("p3.json"))
n = lambda p, *k: sum(p["n"][x] for x in k); b = lambda p, *k: sum(len(p["bad"].get(x, [])) for x in k)
C = []
def add(p, name, note, *k): C.append(dict(check=name, compared=n(p, *k), mismatches=b(p, *k), note=note))
def raw(name, c, note, m=0): C.append(dict(check=name, compared=c, mismatches=m, note=note))
add(p1, "Transfer: answers per branch and state", "own solver; before, after, removed, restored, other scope, withdrawn", "answers")
add(p1, "Transfer: donor forecasts and two-source elimination", "40 donors; rules of 48 branches in three states", "forecasts", "rules from receipts", "prior state")
add(p1, "Transfer: question selection", "trace, forecast, separation; warm and cold", "selection")
add(p1, "Transfer: decisions and scored rows", "", "decisions", "scores.json", "scores.jsonl")
add(p1, "Transfer: totals", "trace = forecast: accept +38 net, keep and defer +37, 0 new wrong, 0 when rules are removed; separation over ties 17.5 (15 to 21)", "arm totals", "separation over ties", "rule kinds")
add(p1, "Digests of plans, states, decisions", "file times also in the planned order; 32 frozen files unchanged", "digest")
raw("Store: own SQL on 48 main files, 48 copies and 48 clean rebuilds", 779, "53 of 53 live rules rest on two or more live unrevoked origins; all receipts and wholly dependent rules of the 40 revoked origins are inactive; rebuild equal 48 of 48")
raw("Store: counts", 86, "25 rules before withdrawal, 5 after, all 5 in five-receipt branches; 40 of 40 replays answered withdrawn, revoked, revoked, unresolved")
raw("Store: 12 old branches", 48, "old code 16 rules before and 16 after withdrawal; repaired store 16 and 0")
for s, t in (("natural", "1,659 changes in 452 stories, 25 clashes in 21 stories"), ("challenge", "57 cases, 25 clashes")):
    add(p3, f"Clashes, {s}: changes, rivals, menus, NO answers, hash choice", t, *(f"{s} {x}" for x in ("rows: set", "rows", "clashes", "hash choice")))
    add(p3, f"Clashes, {s}: truth of every claim and outcome per clash", "", s+" claims")
    add(p3, f"Clashes, {s}: policy totals and differences", "three checkers, both fallbacks", *(f"{s} {x}" for x in ("metrics", "policy totals", "differences", "right minus wrong")))
add(p3, "Challenge: category, fault type, reference, cells", "", "challenge category", "challenge fault type", "challenge reference", "cells")
add(p3, "Natural: reference and reading counts", "237 exact, 404 right, 24 wrong, 24 open", "reference answers from true links", "reading")
raw("Main difference, new seed and 20,000 draws", 2, "right checker +11.0 (2.0 to 22.0); 5 % errors +10.63 (1.93 to 21.01)")
P = ["No wrong number was found.",
 "The +11 is a difference of right minus wrong. It equals 5.5 more right answers (18.5 against 13 of 25). It comes from 5 stories that improve, 1 that gets worse and 15 that do not change; an exact sign-flip test over stories gives p = 0.063 with a right checker and 0.040 at 5 % errors. The word 'beats' is stronger than this carries.",
 "The benefit of the alert order is not shown: with a right checker, alert first exceeds a plain choice from the difference pool by 0.67 (0 to 2), from one story. The plain difference choice also exceeds keep, by 10.33 (1.33 to 21.33).",
 "With accept as the fallback the difference to keep is +11.12, but the interval is -6.2 to 28.7. The clear interval holds for the keep fallback only.",
 "The checker knows only links stated in the story. One claim marked false is implied by the true links, and it causes the only loss; counted as true, the main difference is +12.0 (+11.5 at 5 %). Five further claims in alert-first menus, in 5 clashes, cannot be decided from the stated links.",
 "The gains by rule kind (25 newly settled, 28 confirmed only) add to 53 although the trace arm gained 38: 15 gains in episodes with both kinds are counted twice.",
 "The 25 constructed clashes are reported as 25 stories but use 18 distinct true graphs. Resampling by graph hardly changes the interval (0 to 12; at 5 % -0.2 to 11.3)."]
Q = ["The composition table was taken from the stored partial tables and matches the published one; lexicon, inverse and type list are the project's.",
 "Only correct rules are restored in the natural set, so the result says nothing about wrongly learned rules. On constructed clashes the same policy gains 6.0 (0 to 12) and at 5 % errors 5.5 (-0.2 to 11.3).",
 "The interval resamples only the 21 clash stories. Over all 452 stories it is about 1 to 24, and 1.5 to 22.9 at 5 % errors.",
 "The natural set stopped at 452 of 600 stories by a time limit during drawing, before any reading. All 452 were read. This costs precision; no source of bias was found.",
 "No policy code receives the reference. Natural stories are kept only if the correct rules give the reference answer on true links; this uses truth, not readings, and restricts the population.",
 "Natural set and panel share no full wording, household, identifier or relation chain. They share the generator, the reader and 402 masked single sentences from one template pool.",
 "Replies lay on disk before the plans were locked. Digests, file times and code order agree with the planned order, but files cannot prove that nothing was read early.",
 "The 8 transfer episodes use 4 rule pairs, each twice, and were chosen so that a rule can be earned."]
json.dump(dict(checks=C, problems=P, limitations=Q, seconds=36), open("summary.json", "w", encoding="utf-8"), indent=1)
for c in C: print(c["compared"], c["mismatches"], c["check"])
print(sum(c["compared"] for c in C))
