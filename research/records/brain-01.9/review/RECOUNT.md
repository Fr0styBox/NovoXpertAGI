# Independent recount of Brain 01.9

**Verdict.** Every number checked is confirmed. "No gain shown" stands, but section 7 of the plan calls so few third questions "uninformative", not "no effect". `decision.json` does not say this.

## To correct or state
1. Only 2 of 11 pairs had a third question. An interval above 0 needs at least 4 positive pairs, so with these replies the test could not succeed.
2. The plan names 12 challenge pairs; 11 (22 episodes) exist. The threshold of 8 is met.
3. The reason "no forced value without two families" (12) merges two cases: no lesson value forced (7), every forced value already supported (5).
4. Not among the 33 frozen files: the native solver and `lock_score.sh` (changed 11:42, after the freeze). No effect found; my own solver agrees everywhere.

## Agreement
Chosen histories, clean / mixed / two wrong:
- 21101-B: 17 / 17 / 12 (pairs 11 / 11 / 7)
- 21101-A: 17 / 17 / 13 (11 / 11 / 7)
- 21101-S: 17 / 17 / 12 (11 / 11 / 7)
- 22307-B: 15 / 15 / 9 (10 / 10 / 6)

Per route, all 14,976 challenge table entries and all 2,296 to 2,717 tree nodes agree, as do forecasts, proof slots, references and served rules. Largest differences: means below 1e-12, interval ends 0.0060 on the primary route and 0.0095 on any (other seed). No interval changes its reading.

## Primary route
| Contrast | Mean | Interval |
|---|---|---|
| mixed, F3 - UNI | 0 | 0, 0 |
| mixed, F3 - U | +0.154 | +0.065, +0.262 |
| mixed, F3 - N | +0.206 | +0.126, +0.288 |
| mixed, F3 - W | -0.017 | -0.051, 0 |
| mixed, W - R-matched | +0.061 | 0, +0.131 |
| mixed, D - U | -0.040 | -0.115, +0.029 |
| two wrong, F3 - U | +0.371 | +0.207, +0.533 |
| false world, clean, F3 - U | -0.399 | -0.472, -0.326 |
| false world, mixed, F3 - U | -0.102 | -0.167, -0.041 |

## Why the primary result is zero
Structural. In 15 of 17 mixed histories no third question was allowed: 7 no lesson value forced, 5 already supported, 2 no dispute, 1 no question could earn support. In c10 and c12 there were 9 and 13 eligible questions and the arms chose differently, but every eligible question led to the same served rules.

## Leakage
All 33 digests match. The locks were written 12:21 to 12:43, before the first scoring at 13:09:14, and match the lock logs. They hold no reference field and no held-out problem, and list every possible reply.

## Attempts to refute
F3 - UNI stays 0 on all routes, over all 24 registered and all 48 mixed histories, and with the 01.8 recovery order. No error against the plan text was found.

## Limits
Hash encodings and the strict reply rule were read in the frozen code. Word list and composition table are shared. Stream, safety, store and other noise conditions were not recounted.
