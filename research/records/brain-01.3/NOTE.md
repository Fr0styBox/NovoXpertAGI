# Brain 01.3 return

27 December 2026. Simulation, research only, nothing on by default. Aggregates and three de-identified examples. Details in `metrics.json`.

400 new stories (200 with 4 relations, 200 with 8), one reading each, the same reader and solver as 01.2T. Every arm has the free reverse rule. Plan, code, stories and hidden questions were frozen before the reading. Q2 and Q3 were opened after every state was locked.

## Result first

**Knowing the current question is worth a lot. Our YES/NO probe adds nothing to it at the primary budget.** With 25 checks per 200 stories and a checker that is wrong 5 % of the time, T has 8.5 more correct answers than H. W, which only asks whether a claim lies in the proof of the answer and then follows H, has 1.3 more than T, 2.5 fewer wrong answers and 12.5 fewer wrong pairs in the graph. By the rule written before the run, the value of the probe is unresolved. The probe helps only at the smallest budget and on long stories: at 10 checks T leads W by 3.8 on eight relations; on four relations it is 0.8 behind with two stories differing, which is inconclusive.

**Why: the probe finds claims that matter, not claims that are false.** 29 of the 56 priority claims carry no alert, and all 29 were true. T spent 19 of its 50 checks confirming them. W asked claims that are in the proof and look suspicious. On eight relations T's gain is complete after 13 checks; its last 9 checks went to unalerted, true claims, 8 of them in stories that were already right. W kept finding errors: 21 of its 25 claims were false against 15 for T. The tiers are also fixed one claim at a time, so they miss a false claim whose removal only opens the answer or needs a second removal. T - W therefore mixes the probe with the use of alerts and an exhausted queue; it is not a clean test of probing alone. An order that multiplies the two (how likely false, how much it would change) is the next thing to test; it is a hypothesis from this panel, not a result.

**A fixed reservation (Mix) is not supported.** Answers now and later barely move; the graph gets better. At 10 checks it costs 4.6 current answers.

**The second check of T2 does not pay.** It mostly confirms true repairs and, on eight relations, halves the number of claims it can reach (13 of 25). If both checkers are known to share a source, T2 repairs no current answer at all.

| 400 stories, Q25, 5 % error, mean of 10 replicas | Q1 correct | Q1 wrong | Q1 open | Q2 correct | Q3 correct | Wrong pairs | True links lost |
|---|---:|---:|---:|---:|---:|---:|---:|
| No check, free rule | 374 | 19 | 7 | 392 | 380 | 248 | 0 |
| H | 378.6 | 14.3 | 7.1 | 392.8 | 385.5 | 203.5 | 0.3 |
| W | 388.4 | 2.3 | 9.3 | 394.1 | 387.8 | 199.8 | 1.4 |
| T | 387.1 | 4.8 | 8.1 | 393.3 | 385.2 | 212.3 | 1.2 |
| Mix | 386.3 | 4.4 | 9.3 | 393.4 | 385.5 | 204.4 | 0.2 |
| T2 | 387.1 | 5.6 | 7.3 | 393.7 | 385.4 | 222.6 | 0 |
| D (our addition) | 387.6 | 4.3 | 8.1 | 394.0 | 385.4 | 211.3 | 0 |
| S (secondary) | 391.7 | 2.0 | 6.3 | 393.3 | 387.5 | 209.8 | 1.2 |
| P (secondary) | 393.1 | 2.4 | 4.5 | 395.0 | 387.3 | 209.3 | 1.2 |

## Contrasts at Q25, 5 % error, by length

Stories up / down: stories whose replica mean is higher / lower. "Checks" is the mean number of claims that the first arm asks and the second does not; for T2 and D it is the reverse. Floor set before the run: fewer than 3 different checks or fewer than 5 changed stories is inconclusive. In `metrics.json` the field `different_checks` counts one direction only, so it shows 0 for T2 - T and D - T; the numbers here are the reverse direction.

| Contrast | Length | Checks | Q1 correct (up / down) | Future mean (up / down) | Wrong pairs | Reading |
|---|---:|---:|---:|---:|---:|---|
| T - H | 4 | 14 | -1.0 (3 / 3) | -1.2 (2 / 4) | +6.7 | H not beaten |
| T - H | 8 | 25 | +9.5 (12 / 4) | +1.3 (5 / 5) | +2.1 | T better now |
| T - W | 4 | 18 | -0.2 (6 / 2) | -0.1 (6 / 3) | +2.7 | equal |
| T - W | 8 | 12 | -1.1 (3 / 5) | -1.7 (0 / 6) | +9.8 | W not beaten, better later and on the graph |
| Mix - T | 4 | 1 | -0.2 (0 / 1) | -0.1 (0 / 1) | +0.4 | inconclusive |
| Mix - T | 8 | 10 | -0.6 (3 / 1) | +0.3 (3 / 0) | -8.3 | answers inconclusive, graph better |
| T2 - T | 4 | 4.6 | -0.1 (1 / 2) | -0.4 (1 / 2) | +4.5 | inconclusive on answers |
| T2 - T | 8 | 12 | +0.1 (4 / 4) | +0.7 (4 / 1) | +5.8 | no gain, graph worse |
| D - T | 4 | 0.6 | +0.1 (1 / 0) | +0.2 (2 / 1) | +0.1 | inconclusive |
| D - T | 8 | 0.5 | +0.4 (3 / 0) | +0.3 (3 / 0) | -1.1 | inconclusive, no loss seen |
| S - T | 4 | 4.2 | +1.9 (2 / 0) | +0.8 (2 / 1) | -2.4 | inconclusive, positive |
| S - T | 8 | 3.1 | +2.7 (3 / 1) | +0.4 (1 / 1) | -0.1 | inconclusive, positive |
| P - S | 4 | 3.3 | +1.4 (2 / 1) | +0.8 (2 / 3) | -0.5 | inconclusive |
| P - S | 8 | 0 | 0 | 0 | 0 | empty |

The length reversal in T - H is real in this panel: four-relation stories have only 16 priority claims, 10 of them unalerted and true.

## Prespecified secondary conditions, 400 stories, Q1 correct

| Arm | Q10 clean | Q10 5 % | Q10 10 % | Q25 clean | Q25 5 % | Q25 10 % |
|---|---:|---:|---:|---:|---:|---:|
| H | 373 | 372.9 | 373.0 | 379 | 378.6 | 378.4 |
| W | 383 | 382.6 | 382.3 | 390 | 388.4 | 387.0 |
| T | 386 | 385.6 | 384.7 | 388 | 387.1 | 385.0 |
| Mix | 381 | 381.0 | 380.5 | 387 | 386.3 | 385.2 |
| T2 | 382 | 381.6 | 381.2 | 388 | 387.1 | 386.2 |
| D | 386 | 385.6 | 384.8 | 388 | 387.6 | 386.3 |
| S | 386 | 385.7 | 384.9 | 393 | 391.7 | 389.8 |
| P | 386 | 385.7 | 384.9 | 395 | 393.1 | 391.2 |

Errors of 5 % cost T about 1 answer at Q25, errors of 10 % about 3. H loses less because it asks claims that rarely decide an answer.

**The free rule.** At Q0 it adds 5 correct answers and 3 wrong ones (369 to 374 correct, 16 to 19 wrong) and repairs 9 hidden answers. With the fill removed from answering only (same lists, same replies), T - H at Q25 and 5 % is +7.3.

**Hidden questions.** 28 of 800 were not correct before any check, so there was little to win. Checks bought for Q1 also changed a hidden answer in about 8 stories per run with T. T repaired 8.8 hidden answers and damaged 2.3; W repaired 11.4 and damaged 1.5. This is transfer inside one story only.

**Second checks (Q25, 5 %, both strata).** T2 buys 16.6 per run. D buys 1.1: only when the reply contradicts what earlier stories say about claims with the same alerts. D removes every false NO that T applies here, but too few wrong replies fell on decisive claims (5 and 9 over ten replicas) to call it better. Its assumed error equals the true rate at 5 %, which favours it.

**Correlated checkers, 5 %.** Known shared source: T2 repairs no Q1 at all (374.0, as without checks); D keeps 387.6, because it needs few confirmations. Hidden shared source: T2 387.6, D 387.2; D's protection is lost, as it must be. These are simulations, not checker reliabilities.

**P.** It proposed 3.3 unread relations per run at 5 % (all on four relations). 0.5 proposals per run fell on the pair of a hidden question, where a YES states that answer directly. Read P's hidden scores with that in mind.

## Three examples (people renamed)

1. **Helps.** Four relations, clean. The reader gave P9-P5 a wrong relation word. One NO. Q1 changes from wrong to right, and Q3 about P7-P5 is repaired too, with no further check.
2. **Harmed by a false NO.** Eight relations, 5 %. A true claim, P4-P6, without any alert, gets a wrong NO. Q1, Q2 and Q3 were all right; afterwards two are wrong and one is open. D asks a second time here.
3. **Harmed by two correct replies.** Eight relations, clean. Two false claims get a NO each. Either NO alone repairs Q1. Both together leave no path: Q1 stays open and Q3, right before, is lost. A NO removes; it does not restore.

## Deviations and repairs

- **Wrong first scoring of Q2 and Q3.** The hidden questions were stored as positions in the generator's order of people, but saving sorted the names. The first scoring therefore read other pairs (45 of 800 right at Q0). It was visible at once. The same seed reproduced the same stories, and the same drawn pairs were written again with the right positions. On the true graph all 800 stored answers then agree. No draw, answer, plan, reply or lock changed. Q1, graph and cost values are identical in both scorings. The first scoring is kept.
- **A doubled label.** A noisy checker confirmed two contradictory claims in one story (Mix, two replicas per rate). The frozen count kept one of the two labels at random. It is now always counted as wrong; effect 0.2 pairs.
- Tier rule against 01.2T: both hypothetical branches use the free rule. 8 claims lost and 28 gained priority. 39 of 56 priority claims rest on a filled branch.
- D's prior comes from the 300 disclosed teaching stories of 01.1, by alerts and priority. The priority cells are small (15 unalerted, none false).
- "One reading" is one captured pass and one identical repeat per story as a replay check (800 passes, 400 of 400 bit-equal).
- Post hoc and exploratory: T with W's order as fallback instead of H gives 388.0 at the primary point.
- Your 9 tests passed.

**Recount.** A second agent with its own code checked 10,400 replies, 3,776 tiers and proof memberships, all slots and 1,712 scores and contrasts: no mismatch. It also confirmed all 800 repaired hidden questions, and that the locks are older than the repair (by file times). Not checked: P's choice of proposals and the reader's output. This is internal, not independent evidence.

## Limits

One seed, synthetic kinship, one reader, simulated errors, our own tests, no independent evidence. The ten replicas share the same 400 stories; no p-values are given. Few stories can change at all, so most small contrasts stay open.

## Next step and what would refute it

Compare one score, chance of being false times effect on the answer, with W and S on a new frozen panel. Its chance term comes from alerts and earlier stories, its effect term from the trace. Repaired claims should offer the reader's next candidate, so that a NO does not only open a hole. It is refuted if it does not beat W at Q10 or does not equal W at Q25 with 5 % error. Mix, T2 and the plain probe need no further run.

## Cost and resume

10.3 of 25 minutes, both rehearsals, the failed start and all rescoring included; the recount used about 0.8 minutes more. One process, two threads, no training, no download, no network, no teacher. Nothing is left to run. Every step is restartable and refuses to overwrite its result; to verify the freeze and repeat the scoring from the project's run folder: `python -B freeze.py` and `python -B rescore.py`.
