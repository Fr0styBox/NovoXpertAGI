# Recount of Brain 01.6

Own solver, gate, probe ranking and scoring; only the vocabulary, rule table and slot classes were imported. Counts per part are in `summary.json`. Compute: about 53 s.

## Result
Everything on fresh stories matches: forecasts (480), gate and grades (181 attempts), probes and replies (160), siblings (384 cases, accept and keep), C1, C2, C3, store answers (192 cases in five states), and `extra.json`.

**One real bug, retrospective indexes only.** `study16.py` caches each story under `(story, rules)` without the slot pair. Two twin pairs that learned the same slot index and value share the result. This reproduces all 812 locked retrospective rows exactly. 34 rows are wrong: 29 should not exist and 5 have wrong content. 13 rows are missing. Correct total: 796. The remaining mismatches in `summary.json` all follow from these rows. Fresh index stories belong to one episode and cannot collide.

| Alert and both options, old stories | n | twin pairs | index net, route / rule first | index + siblings, route / rule first |
|---|---:|---:|---:|---:|
| wrong bundle, locked | 30 | 4 | 5 / 0 | 40 / 118 |
| wrong bundle, corrected | 28 | 3 | 3 / -1 | 37 / 105 |
| right bundle (unchanged) | 23 | 3 | 20 / 3 | 230 / 213 |

Joint totals repeat the sibling score of a snapshot for each index. The corrected wrong rows are 8 snapshots.

## Sentences
**a. Fair with changes.** Numbers confirmed: stress +2.00, +0.75, +4.67, 0.00; clean with 5 % errors -0.05, -0.05, -0.175, -0.175. Add: (1) the tie is a miss, not lack of damage: both snapshots of that pair were asked and both got a YES. (2) A truthful NO restores "no lesson", and siblings were chosen so that damage is possible, so the sign is largely built in; coverage is what was measured. (3) The +0.75 rests on one disputed snapshot of three. (4) "No loss on clean" rests on 6 questions; 2 of 8 clean snapshots had none. (5) With 5 % errors the check pays only if more than about 6 % of admitted bundles are wrong (0.1125 against 1.82).

**b. Fair with changes.** Coverage peer .50 .25 1 1, fresh 0 .50 .25 .50, leftover 0 0 .75 1. Fresh against leftover is 1 win, 1 tie, 2 losses. In actual disputes peer against fresh is only 2 wins, 1 tie, 1 loss. Peer donors come from screened menus: 25 of 48 donor slots were usable, against 7 of 48 for the unscreened fresh bank. The contrast measures screening at least as much as "peer".

**c. First half fair** (192 fresh scenarios, 1 alert, 0 with both options). **Second half: use the corrected numbers.** Rule first minus route on wrong bundles: +4.33, +4.83, -0.54 in three pairs, not four; the +3.00 of the fourth came only from borrowed rows. The gain is all in the siblings; on the index itself the fact check is better. On right bundles the route wins in 2 of 3 pairs and ties in one.

**d. Fair as logic, narrow as evidence.** 9 of 9 confirmed, but these are 4 snapshots, 5 distinct questions and 2 twin pairs, all half-wrong bundles. With a true reply and a right reading it could hardly be otherwise. Add "and only against the rival values it separates".

**e. Change.** 70, 61 and 81 are right. "Costs nothing on clean" was not tested: no clean sibling had an old answer that the new rule contradicted, so keep and accept are identical there. Without the exposed siblings the order reverses under stress: keep 14, probe 25, both 25 (no check 13, no lesson 30). Keep still lets all 22 wrong openings through.

**f. Fair with context.** 86 against at most 81. In one twin pair the probe does reach the no-lesson level (6.5). Stress contains only bundles that are wrong at least in part, so this is close to a ceiling. On clean snapshots learning brings 70 against 48.

**Holding back untested rules** (numbers confirmed): joint bank 61 to 72 under stress, 70 to 65 on clean. The stress gain comes from one twin pair (from two for the leftover bank). Exploratory only.

**STOPs** (confirmed, 7 of 7): stronger than claimed, since one single endpoint separates all rivals in every case. On reference links the true answer exposes the wrong rule at some endpoint in all 3 wrong cases.

## Missing from the sentences
- 28 wrongly admitted stress attempts are 14 snapshots, 10 distinct bundles and 9 distinct wrong single rules. The 11 joint-bank questions under stress use 6 distinct stories.
- "Stress" excludes 7 of 52 attempts that ended with a right bundle, 9 with no admission and 8 with no unique false answer.
- All 14 stress snapshots needed two coherent false receipts. One false receipt never passed the gate (0 of 33).
- The probe order matters: the hash-order pick turns the tied pair into a gain (68 against 61 in total; read from metrics.json, not recounted).
- Each wrong snapshot of an episode is scored on the same 12 siblings; totals such as 61 or 70 are not independent cases.

Not recounted: the ranking that chose the second donor after a false prior, the database files, the reader.
