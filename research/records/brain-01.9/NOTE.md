# Brain 01.9: does choosing the third question help?

**Decision under the frozen rule: no gain shown.** The targeted third question (F3) equals one uniform draw from the same eligible questions (UNI) in all 11 pairs: mean 0, interval [0, 0].
**This panel could not have shown a gain.** A third question was asked in 2 of 17 mixed histories (2 of 11 pairs). An interval above zero needs at least 4 positive pairs. Section 7 of the plan calls this uninformative, not "no effect". `decision.json` prints only the first sentence; it is kept as produced.
Nothing is promoted, and deployment stays blocked (section 5).

3,560 fresh synthetic stories, 46 episodes in two disjoint panels, 48 held-out problems each. Three readers read every story. Utility = (right - wrong - accepted without support) / 48 per history, averaged over histories, episodes and pairs. Intervals: paired bootstrap over pairs, 95 %.

## 1. Primary comparison
After two questions the gate usually leaves nothing to ask. No third question was allowed in 15 of 17 mixed histories: 7 had no lesson value forced by the replies, 5 had every forced value already supported, 2 had no dispute, and in 1 no question could earn support. In the other two there were 9 and 13 eligible questions. F3 and UNI chose differently, and **every** eligible question led to the same served rules. The result is the same on all four reader routes, over every mixed history, and with the recovery order of 01.8 (4 third questions).

## 2. What the repair does with truthful replies (primary route)
| Arm | Mixed: utility | right / wrong / open | wrong slots | Two wrong: utility | right / wrong / open | wrong slots |
|---|---:|---:|---:|---:|---:|---:|
| N, no lesson | 0.295 | 271 / 14 / 327 | 0 | 0.290 | 182 / 7 / 243 | 0 |
| U, unchecked | 0.347 | 405 / 116 / 91 | 17 | -0.010 | 160 / 146 / 126 | 24 |
| R-matched | 0.457 | 413 / 21 / 178 | 2 | 0.360 | 246 / 22 / 164 | 2 |
| **E+-matched** | **0.575** | 499 / 20 / 93 | 2 | 0.274 | 238 / 60 / 134 | 10 |
| W | 0.518 | 451 / 20 / 141 | 2 | 0.360 | 246 / 22 / 164 | 2 |
| F3 = UNI | 0.501 | 442 / 20 / 150 | 2 | 0.360 | 246 / 22 / 164 | 2 |
| D, durable hold | 0.307 | 290 / 20 / 302 | 2 | 0.246 | 182 / 22 / 228 | 2 |

17 mixed histories (11 pairs), 12 with two wrong slots (7 pairs). On 17 clean histories every checked arm equals U (0.675; N 0.295): truthful questions cost nothing there.
- F3 - U on mixed lessons: +0.154 [+0.064, +0.259]. F3 - N: +0.206 [+0.128, +0.287].
- W - R-matched: +0.061 [0.000, +0.125]; F3 - W: -0.017 [-0.051, 0.000]. The third question with its stricter gate is not better than W, which asks none.
- E+-matched - R-matched: **+0.117** [+0.057, +0.180] on mixed lessons and **-0.086** [-0.150, -0.031] with two wrong slots. The conflict seen in 01.8 repeats on a fresh panel: which one is better depends on how often both slots are wrong.
- 22307-B, not used in development, has the same order of arms: mixed U 0.315, R 0.420, F3 0.452, W 0.465, E+ 0.511.
These contrasts are secondary and not corrected for multiple comparisons.

## 3. A shared wrong checker is the larger problem
Every reply taken from one false world (exact expectation):

| | U | R-matched | W | F3 | E+-matched | D |
|---|---:|---:|---:|---:|---:|---:|
| Clean lessons | 0.675 | 0.260 | 0.278 | 0.276 | 0.341 | 0.325 |
| Mixed lessons | 0.347 | 0.243 | 0.245 | 0.245 | 0.219 | 0.305 |

F3 - U is -0.399 [-0.474, -0.326] on clean and -0.102 [-0.167, -0.039] on mixed lessons. Two families do not help if one mechanism answers for both. In the simulated row where two **independent** checkers must agree, the harm on clean lessons practically disappears (0.675) and most of the gain on mixed lessons stays (W 0.495, F3 0.477). That row is a simulation; this study has only one real origin of verification.

## 4. The first question
The gap found in 01.8 is mostly closed. The first question exposes the wrong slot in 12 of 17 mixed histories with slot coverage first, against 10 with the world count first, on the expanded menu. The standard menu reaches 12 with either order, so the expanded menu shows no advantage on mixed lessons. With two wrong slots the standard menu contradicts in 12 of 12, the expanded one in 9 (3 unknown replies). COVER asked 32 questions where the natural flow asked 29.

## 5. Safety and store
- **Looking again at the weakest link** with another reader's view: it blocked no correct repair on mixed lessons and 1 of 11 where the reading was right, two wrong slots. With wrong checkers it held 17 of 105 contradictions on clean lessons, so the effect is small (0.276 to 0.286; 0.337 if the old lesson is kept while holding). The other reader has the same design and training texts and is not an independent checker.
- **Abstaining where the reciprocal part disagrees** did not help: on clean lessons it removed 5 right answers and no wrong one; on mixed lessons 3 right and 2 wrong.
- **Durable memory held.** In 108 jobs with a false checker the experimental view changed 77 times, the durable lesson was held 77 times and overwritten 0 times. The price is coverage: D serves less than every repair arm.
- **Store:** 238 jobs with a restart before every step, no difference to memory; both rebuilds 238 of 238; 4,510 single withdrawals without a difference; late and stale copies refused; 13,090 of 13,090 probes refused in 1,190 guarded asking processes.
- **Deployment gate: blocked.** New wrong answers against the no-lesson state exist (mixed: 8 of 183 new answers under F3), and the required second origin of verification does not exist here.

## 6. The unselected stream
24 consecutive stories, nobody looks at the hidden slots, 24 episodes, episodes without a lesson count.

| Row | Episodes with a lesson | N | With lesson | Difference |
|---|---:|---:|---:|---|
| First drawn story as prior | 5 | 0.357 | 0.422 | +0.065 [+0.021, +0.114] |
| **Ours: learner picks its first story** | 13 | 0.357 | 0.479 | +0.122 [+0.077, +0.168] |
| Ours, 48 stories | 17 | 0.357 | 0.522 | +0.165 [+0.109, +0.222] |

Every lesson was right and filled one of the two slots, so the stream never produced a mixed lesson. The challenge panel is built to contain them; its rates say nothing about how often they occur. The learner's choice uses read links only and was registered before the freeze, outside the decision.

## 7. Checks
- Kit of 01.8 reproduced before the start (`verify.py --with-store`, all six parts).
- An agent without our metrics code rebuilt choices, forecasts, served rules and the main contrasts on all four routes: 14,976 challenge table entries per route, no difference; means within 1e-12. It did not recount stream, safety, store or the other noise conditions.
- Second solver under other names for all words: 573,696 answers, 0 different. Renumbering: 0 of 38 histories different. No family shared with 7,419 training families or earlier panels, no wording repeated. 569 relation chains occur both among donors and among held-out problems; the stories differ.
- 33 frozen files unchanged. All locks were written before the first scoring.
These are internal checks. Generator, reader and checker belong to one family of tools, the replies are simulated, and no outside team has repeated the study.

## 8. Corrections and limits
All entries with time and what was visible: `records/CORRECTIONS-19.md`. The main ones:
- 11 of the planned 12 challenge pairs exist (22 of 24 episodes); no unit was added.
- After the freeze only the record script `proofs19.py` and the export were changed, before any main result: a row label had the same name as a private word and would have revealed one entry of the word map; repeated rows depended on the number of parts; candidate lists were cut at four. No score uses this script.
- `lock_score.sh`, which only orders the steps, and the reader package's own solver are not among the frozen files.
- The reason "no forced value without two families" in the rows merges the two cases separated in section 1.
- Development showed few third questions before the freeze (0 of 4). We registered a secondary comparison and kept the primary question of the kit. In hindsight the primary question needed a power check there.
- The recheck, W1/W2, planned pair and stream rows are secondary or ours; none can promote anything.
