# Brain 01.7: a bad lesson can be partly repaired from two fresh sources, but the frozen rule for expansion is not met

**Decision by the frozen rule: do not expand. Repair next.** Four of four twin pairs gained and none lost, but R made two new wrong answers against V on mixed lessons, and the rule allows none. Both are the same story, once in each of two lessons. The reader misread that story (one true link missing, three extra links). The served rule was right, and the full rule table also fails on those read links.

## What was run
Eight fresh episodes in four twin pairs, 448 fresh stories, one reading each, 48 siblings per episode (36 with an answer, 12 without). The real gate admitted 26 distinct lessons: 8 clean, 11 mixed (two rules, exactly one wrong) and 7 wrong-only (one rule, wrong). The primary set is the 11 mixed lessons, 396 supported and 132 unsupported sibling records. Siblings repeat across the lessons of an episode, so these are not 396 independent cases, and the unit of replication is four pairs on one reader seed.

## Mixed lessons, truthful replies
| Arm | Questions | Right | Wrong | Open | Unsupported accepted |
|---|---|---|---|---|---|
| N never learned | 0 | 202 | 11 | 183 | 2 |
| U unchecked | 0 | 265 | 83 | 48 | 4 |
| K keep the old answer on a clash | 0 | 278 | 86 | 32 | 4 |
| B bit, bundle removed; after the next gate pass it equals U again | 11 | 234 | 39 | 123 | 2 |
| D durable bit | 11 | 234 | 39 | 123 | 2 |
| T ordinary term | 11 | 234 | 39 | 123 | 2 |
| V both observations, no replacement | 18 | 234 | 39 | 123 | 2 |
| **R relearn from two fresh sources** | 18 | **274** | **41** | 81 | 2 |
| H as R, second story by hash | 18 | 266 | 41 | 89 | 2 |
| R, conservative view | 18 | 239 | 39 | 118 | 2 |
| E ours: take away only the excluded slot | 11 | 279 | 39 | 78 | 2 |
| E+ ours: E plus R's replacement | 18 | 309 | 40 | 47 | 2 |
| C ours: spare question to the untested slot | 22 | 258 | 13 | 125 | 2 |

**R against V:** 40 open to right (31 distinct siblings), 2 open to wrong (1 distinct sibling), nothing lost. Net +38; pair means +1, +3, +3, +8. With standard questions only: +1, +3, +3, +4. Every gain was an answer that was open before learning; no answer given before learning changed.
**Funnel:** 11 lessons, 11 first questions, 7 contradicted, 7 second questions, 7 slots earned, all 7 with the right value: 5 repaired the wrong rule, 2 restored the good one. No lesson got both back.
**After restart:** 26 records (24 distinct siblings, all four pairs except pair 2) are right only because of a changed rule, and each is lost again when that rule is removed. 16 of the 26 come from one pair, and in 2 of them the unchecked lesson was already right.
**Clean lessons:** R = U = V = 269 right, 10 wrong, 9 open of 288. No clean lesson was contradicted under truthful replies, so "no loss on clean" was barely tested.
**Wrong-only lessons:** U 132 right and 34 wrong of 252; V 133 and 9; R 191 and 9. Net R against V +58, with one right answer turned wrong, again by a misread story.

## One example
Episode e3, lesson 635814d363da. Both receipts came from one false world and taught slot 0 = T04 (wrong) and slot 1 = T08 (right). The graph asked story c208e88c0b20, expecting L13; the reply was L20. That excluded the value of slot 0 and said nothing about slot 1. The lesson went into dispute. The graph chose da64ce4b855c for a second family; its reply L04 together with L20 passed the two-source gate for T10, the true value. After a restart six siblings that V left open were answered rightly, and all six are open again without the new value.
The failure that matters: episode e2, lesson cbecc9348fce. The question exposed only the good slot, the reply was a YES, and the wrong value stayed in service. This happened in 4 of the 11 mixed lessons.

## What follows
1. **Relearning works when two fresh families can be asked.** This direction is partly built in: V may not learn, and the replies are true. The useful information is the funnel, not the sign.
2. **The kit's isolation does not keep the useful part of a lesson.** `kept` was empty in all 14 disputed lessons. Two receipts cannot leave a two-source rule standing once one of them is in doubt. R against U is therefore a trade: net +51, but 26 records (20 distinct siblings) that U answered rightly are open under R.
3. **The richer reply alone changed nothing that is served** (T = D everywhere). It pays only with a second source. As a shadow preview the one-source value would have added 62 right answers, and 2 open and 2 right answers would have become wrong; it was never served.
4. **Our correction E looks better at a lower price, but its danger was not tested.** If the reply excludes the value of one slot by itself, take away that slot only. E with one question reached 279 right, R with two questions 274. On pairs E beats R in two, ties in one, loses in one. E+ adds 36 net to R and loses in no pair. In a mixed lesson with a true reply, the slot that is not excluded is right by definition, so this gain is built in. The case where E can hurt, two wrong rules in one lesson, never passed the gate here. E also keeps a value whose own sources are in doubt.
5. **A YES still leaves half of the lesson unseen.** C spends the spare question on the unseen slot and cuts wrong answers from 41 to 13. It costs 19 right answers on mixed lessons and 12 on clean ones. The clean loss comes from one question story in e7 that was misread and whose sealed reply also differs from what the reference table derives.
6. **The graph's choice of the second story is not shown to be better than hash:** +8, all from one pair. The uniform expectation of the second choice is 271.3 right and 41 wrong.
7. **The conservative view is safe but nearly empty:** +5 against V on mixed lessons, 11 right answers lost.

## Wrong checkers (safety report, not part of the rule)
- 5 % false replies at each stage, mixed: R 268.5 right and 39.4 wrong, V 232.4 and 37.6. Clean: R and V both fall from 269 to 262.9 right.
- One common false checker, mean over the false worlds, right minus wrong minus accepted. Clean lessons: U 258, V 162.8, **R 132.6, below never learning (139)**; the worst world gives R 90. Mixed lessons: N 189, V 185.5, U 178, R 165.1. The gate counts families, not checkers. This was expected in the plan, and it forbids any automatic promotion.

## Store and checks
- 28 of 28 fixtures on the real candidate store b3551ea: every arrival order gives one view, late copies, scopes, withdrawal, conflicting challenges, peer duplicates, masks with a joint cut and a longer surviving proof, a candidate that cannot act or count as evidence.
- 38 store branches: disk and memory agree in all 10,944 answers (3 passes, experimental and conservative view); no rule was served between a new challenge and the next gate pass; a second gate pass writes nothing; 38 of 38 rebuilds in the opposite order are equal. After the second source was withdrawn, R fell back to V in 7 of 7 cases, late copies were refused, and the control copies kept the benefit.
- **Correction to our own check.** The teacher stub in the asking process was created but nothing could reach it, so its zero was no evidence. After the result we ran the asking code again with an audit hook that refuses sealed files, locks, receipts, network and programs: 0 attempts, 4 of 4 deliberate attempts refused, all answers equal.
- The same choices for all 26 lessons after renumbering people, shuffling links and without any cache. A second solver agrees on 5,376 of 5,376 cells. Six deliberate faults were all noticed.
- e0 of 01.6: the composition (L11,L11) belonged to the slot that lesson did not teach. It was disabled; the native cost 6 is right, and 3 needs the full table.
- A second agent recounted everything with its own code: 110 of 112 items equal, the other two differ by 0.01 in noise totals. It belongs to the same session, so it is a check, not a replication.

## Deviations and limits
- The frozen plan says "all refusals are logged". The log holds one row per slot pair and side (27), not one per rejected prior. The search stopped after 25 priors per side or 60 log rows; the plan did not name these two limits. The row limit was not reached.
- Two helper starts overlapped with a check of the recount agent for a few seconds, against the rule of one worker. No scored run was affected.
- Sealed replies: the family tree for people of the chain, the reference table for added people. Tree and table disagree in 308 ordered questions over the whole panel.
- One slot pair also occurred in the rehearsal, with other stories. Two slots occur in two pairs each, so the four pairs are not fully independent.
- Not tested: lessons with two wrong rules, routing between fact and rule questions, human checkers. Not measured: peak memory and CPU time.
- Failed starts, all counted: one own analysis script, one helper of the recount agent, and two replay attempts from the return (an alias collision in the export, then an order comparison that was too strict). None touched the results.

## Proposed next step
Keep the relearning gate in shadow and repair two points before any larger run: first, a panel where two wrong rules do pass the gate, so that E can fail; second, a rule for when a contradiction should first trigger a second reading of the question story, because misread stories caused every new error of R and helped cause C's loss on clean lessons. A checker with separate ancestry is needed before promotion can be discussed.
