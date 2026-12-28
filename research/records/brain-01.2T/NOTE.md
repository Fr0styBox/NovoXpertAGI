# Brain 01.2T return

27 December 2026. Aggregates and one de-identified example. Details in `metrics.json`.

Prospective comparison: no 01.2 run existed, so arm T joined the parent plan before the freeze. 400 new stories, 200 with 4 relations and 200 with 8, each read once. Plan, code, stories and labels were frozen before the first reading.

## Result first

**Asking where the decision depends on it beats asking where a relation looks suspicious, on answers.** With the same 50 yes/no questions per 200 stories, T wins 12 answers that H does not and loses 1 that H has (p = 0.003). Twenty questions in total with T (388 correct) did more for the answers than one hundred with H (382).

**A free rule explains much of it at the large budget.** After the run, our recount agent tried a control that was not planned: when a story has no answer, fill every empty reverse slot with the exact inverse, without a question. H with this rule reaches 393 at Q = 50, the same as T. With the rule in both arms T still leads when questions are scarce: 10 to 1 at Q = 10 and 8 to 0 at Q = 25, but only 3 to 1 at Q = 50. The value of the trace is order under scarcity.

**It does not make the graph cleaner.** T leaves 108 wrong pairs and H 103. By the guard written before the run this reads "answer gain at graph cost, no promotion". T stays off by default.

| 400 stories, Q = 50 per 200 | Correct | Wrong | Open | Wrong pairs | Answers gained / lost against C |
|---|---:|---:|---:|---:|---:|
| C, no question | 371 | 13 | 16 | 217 | |
| Random | 371 | 13 | 16 | 212 | 0 / 0 |
| M, least sure reading | 379 | 7 | 14 | 176 | 8 / 0 |
| L, history rate | 380 | 4 | 16 | 110 | 10 / 1 |
| H, graph or text alert | 382 | 3 | 15 | 103 | 12 / 1 |
| B, graph alert | 384 | 6 | 10 | 126 | 14 / 1 |
| A, reread, then B | 387 | 6 | 7 | 109 | 17 / 1 |
| **T, decision trace, then H** | **393** | **1** | **6** | **108** | **23 / 1** |
| S, trace again after each reply (ours) | 395 | 0 | 5 | 103 | 25 / 1 |
| P, S plus unread candidates (ours) | 398 | 0 | 2 | 108 | 28 / 1 |

| Correct answers at Q per 200 | 0 | 10 | 25 | 50 |
|---|---:|---:|---:|---:|
| H | 371 | 375 | 378 | 382 |
| T | 371 | 388 | 394 | 393 |
| P | 371 | 389 | 397 | 398 |

Post hoc, with the free inverse rule added to an arm (not frozen, exploratory):

| Correct answers | Q = 0 | 10 | 25 | 50 |
|---|---:|---:|---:|---:|
| H + rule | 381 | 385 | 388 | 393 |
| T + rule | 381 | 394 | 396 | 395 |
| P + rule | 381 | 394 | 398 | 399 |

Without any question the rule turns 10 open stories into correct answers and 2 into wrong ones.

## By comparison

- **T against H.** Q = 25: 16 to 0. Q = 50: 12 to 1. At 4 relations 3 to 1, at 8 relations 9 to 0, so the effect is mainly in long stories. The chosen lists differ in 17 of 100 questions. In wrong pairs 12 stories are better and 16 worse.
- **B against M.** The graph alert beats the reader's own doubt on the graph: 48 stories better, 5 worse. Answers 7 to 2, unresolved.
- **A against B.** At equal questions rereading helps: 17 stories better, 2 worse in pairs, answers 4 to 1. It costs 564 extra reader passes and 53 seconds.
- **H against B.** The text cue found 62 of the 75 errors that the inverse check cannot see, with no false alarm. It did not improve answers (2 to 4). These are tightly built synthetic sentences. Your own validation count shows many false alarms on other text.
- **L against H and B.** Verified history did not choose better questions (answers 0 to 2 and 1 to 5). No learning across episodes is shown.
- **S against T.** 2 to 0, five stories exposed. Unresolved.
- **P against S.** 3 to 0, four stories exposed, below the limit of five we set. Unresolved. P uses reader scores for relations that were not emitted, which is outside the kit's matched family. It may not propose the pair of the question itself, and the checker confirms stated links only.

## What the gain is made of

T's 23 gained answers: 12 came from a YES that licensed the inverse of a true relation, 1 from a NO that broke a tie or gap, and 10 from a NO that removed a false relation from the shortest proof. So about half of the gain is a missing reverse, not an error found. This depends on the exact inverse rule of kinship.

The lost answer: a false relation was refuted correctly, and the right answer had rested on it. The answer became open. The corrected fact stays corrected, and the open answer is the honest state.

All 26 changed answers in T come from one decisive check. Without that check the changed answer is not reached.

## Trace quality

- The rebuilt derivation equals the solver and the live reader in 400 of 400 decisions (answer and status; cost against the solver).
- For all 7,333 emitted relations the winning token, slot, both person scores and the final score were rebuilt from the same forward pass. Largest difference 1e-6. The observed forward is bit-equal to the normal one.
- 3,745 claims, of which the trace marks 29 as decisive (18 in tier 1, 11 in tier 2). T asks all 29 within Q = 25 and gains 23 answers.
- Both list runs gave the same digest. S and P repeat exactly from their recorded replies. The lists were saved before the labels were opened.

**One example, through the stored graph.** Four relations. The answer was wrong with a proof of three relations. The trace named one parent-child claim in that proof as decisive. The reader's target score was weak there and its margin was the lowest of 14. The checker said NO. The solver then found the longer route of four relations and the right answer. Closing and opening the store kept it. Withdrawing the source removed the check and the old decision came back. A replayed check was refused.

**Recount.** A second agent with its own code checked all 900 replies and 246 values and found no mismatch. It rebuilt all 3,745 tiers and T's list. It found no way for a label to reach a selector; the separation is by procedure, since the label file is readable on this machine. This is internal, not independent evidence.

## Limits

One reader seed, synthetic kinship, a perfect checker, templates shared with earlier panels, our own tests. T sees which question is asked, H does not. That is its purpose, but it makes T an answer tool, not a general detector. No saving of real teacher calls and no learning across episodes is shown.

## Earlier numbers, now tested

Before the plan we traced the 900 finished readings of 01.1 without a model run: 900 of 900 decisions rebuilt, and the text cue marked 140 of the 164 hidden errors without a false alarm. The requested count is therefore available: 40 of 51 at 4 relations and 100 of 113 at 8. Your 14 tests pass here.

## Recommendation

One decision: may the next private pilot use **P's loop** as the brain's question policy, with the free inverse rule added to every arm, H included? The loop is: trace the decision, ask one question, rebuild, ask again, and propose an unread relation when stuck.

The next frozen panel should answer three things that this one cannot:

1. Does the trace still win when every arm has the free inverse rule and few questions (Q = 10 and 25 per 200)?
2. What happens when the checker is wrong in 5 or 10 percent of its replies, and does a second independent check on decisive claims pay for itself?
3. Several questions about the same story. Does repairing one decision help the next one, or should part of the budget go to H?

Rejected if T plus the rule does not beat H plus the rule at Q = 25, or if its lead disappears with 5 percent false replies.

## Cost, restart, rollback

13.8 of 20 minutes, including tests, rehearsal on old development stories, 300 history readings, scoring and the post hoc control. The recount used about 0.2 minutes more. One process, two threads. Solver time for tracing 400 stories: 7 seconds. Peak memory not measured. No training, install, network, push or merge. A planner agent reviewed the plan before the freeze. Its points and the deviations are listed in the plan.

Engine `f80be39` and application `b4a83ab` are unchanged. T lives in the experiment folder only, so there is nothing to roll back. Resume is not needed. Order of commands: `make.py`, `freeze.py`, `read12.py panel`, `read12.py history`, `lists12.py`, `score12.py`, `demo.py`.
