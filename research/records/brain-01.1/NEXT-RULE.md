# Arm F: contrast between verified and refuted bindings (preregistered follow-up)

Runs after T1 to T5 are scored. Own seeds, donors, calibration and scored stories; never joined to the C/D/E panel, its
gate or its verdicts. Budget: at most 35 wall minutes from the parent's 90, one worker, two threads, all in one warm
process (engine `capture` and `replay` with mode `F`, PLAN-11 section 1). No CLI path, no writes to the canonical world,
no training of any network. Frozen in `run\F-FROZEN.json` before stage 0.

## 1. Why (240 non-scored stories, structure only, `probe\probe3_errors.json`)

- Imitation has nothing to pull on: verified earlier weights differ from the current weight by 0.04 log-odds at the median.
- Errors are local and low-margin: 51 extra relations, 16 missing, 6 mislabeled in 240 stories (10 wrong answers).
  33 of the 51 extras are the right word bound to one wrong endpoint. Wrong or missing gold pairs have a pair-logit margin
  of 2.3 at the median (correct 8.9).
- Edge weights can move that much: one cell at 0.20 shifts a pointer margin by 2.8, 32 signed cells by 12.5. Sensitivity
  sits in worlds 0 and 4. So the probes do not show that an edge change cannot repair these errors. They show that the
  earlier rules had no direction. Whether verified and refuted bindings differ in geometry at all is unknown; stage 0 tests exactly that first.

## 2. The statistic (counting only; 128 means, 64 contrasts)

Site class `k` of a cell (anchor token a, mention m), from visible text only: sign of the offset (2) x distance bucket
1, 2, 3-4, 5-8 (4) x whether a sentence end lies between them (2) = 16 classes. For each class, world in {0, 4} and
direction in {anchor_to_mention, mention_to_anchor}: `zV` = mean log-odds of raw weights over verified cells, `zF` = the same over refuted cells.
- Verified cell: (anchor, pointed mention) of the source and of the target of an emitted relation that the family record confirms.
- Refuted cell: for an emitted relation absent from the family record that shares its word and exactly one endpoint with a
  recorded relation, the (anchor, pointed mention) of the wrong endpoint. Other extras contribute nothing.
- One value per root (story) and class: the mean of that story's cells. A class is usable with at least 5 roots on each side.
- `c = zV - zF`, `Q = n/(n+2)` with n the smaller root count, `delta = 0.20 * Q * tanh(c)`.
Nothing else is estimated. No threshold is tuned: the constants above are fixed here.

## 3. Arms on every scored story (same raw capture, full 64-rule table, first unaided decision)

| Arm | Definition |
|---|---|
| C | raw geometry |
| F | every site (`sites()` of the engine) in a usable class gets `delta` added in log-odds to its raw cell, worlds 0 and 4, both directions; 0, 1, diagonal and invalid cells untouched; at most 0.20 per cell |
| F-perm | matched control: the same donors and counts, with the verified/refuted labels permuted inside each class (seed `73210004`), then the same procedure |
| F-down | the same statistic, geometry untouched: for each emitted relation `S` = sum over its two endpoint cells, worlds 0 and 4, both directions, of `sign(c) * (z(w) - (zV + zF)/2)`; a relation with `S < 0` is removed before the solver |

## 4. Data and stages

Natural test pool, `distractors`, half k = 4 and half k = 8, seeds `7321xxxx`, each story its own family, wording disjoint
from NT3 files, LEARN01/02, the probes and the Brain 01.1 cases. Taken in stream order, nothing dropped.

| Stage | Stories | Action | Minutes |
|---|---|---|---|
| 0 | 300 donors | read raw, check against the family record, compute the 64 contrasts, freeze their digest. **Stop rule:** fewer than 4 usable class-world-direction entries, or median `abs(c)` below 0.10: verdict `refuted at stage 0` (verified and refuted bindings share one geometry; no edge rule of this kind can separate them). This is the cheapest decisive outcome | 4 |
| 1 | 100 calibration | harm screen only, run once: if F loses more correct answers than it gains, or adds more false relations than it removes, stop with verdict `harmful` | 2 |
| 2 | 900 scored | C, F, F-perm, F-down from one capture each; outputs locked by digest; then the evaluator opens the family records | 14 |
| 3 | | scoring, replay of every counted repair with `delta` removed, report | 3 |

Total planned 23, cap 35. Size: about 0.3 erroneous relations per k = 4 story and more at k = 8 give at least 270 erroneous
relations in 900 stories; a rule that repairs one in ten with few harms yields about 27 discordant stories, enough for an
exact sign test. Exposure expected: classes are coarse, so nearly every story has shifted cells if stage 0 passes;
5 to 14 of 16 classes usable (about 40 refuted cells per 300 k = 4 donors, more with k = 8). This is a guess and is reported against the count.

## 5. Primary count, test, limits

Per scored story and arm, against C: `R` = gold relations recovered + false relations removed; `H` = gold relations lost +
false relations added; `net = R - H`.
- Primary: stories with `net > 0` against stories with `net < 0` for F, exact two-sided binomial, alpha 0.05.
- Credit to geometry requires all of: (a) primary significant with more positive stories; (b) F against F-perm, paired by
  story on `net`, exact sign test p < 0.05 in F's favour; (c) F against F-down, the same test, p < 0.05 in F's favour;
  (d) harm limits: total `H` at most one third of total `R`; correct answers lost at most 3 and not more than gained;
  no story where a wrong answer replaces an abstention more than twice in total.
- Secondary, reported with exact counts: answer transitions for all arms, recovered missing bindings (the one thing a
  downstream filter cannot do), changed cells, pointer shifts, usable classes, `c` per class.

| Verdict | Condition |
|---|---|
| supported-on-this-panel | (a) to (d) |
| downstream-suffices | (a) holds for F or F-down, and (c) fails |
| nonspecific | (a) holds and (b) fails |
| contradicted | primary not significant, or more negative stories, with exposure in at least 300 stories |
| refuted at stage 0 / harmful / inconclusive | stop rules above; inconclusive when exposure is below 300 stories or the budget ends |

## 6. Leakage blocks

Classes come from tokens and mention positions only. Donor labels come from the family record of the donor itself; no
scored story contributes to the statistic; stage 1 and 2 outputs are locked before any record is opened. The contrast
digest is frozen after stage 0 and before stage 1. One run; no constant, class definition, seed or size changes afterwards.

## 7. Stated beforehand

Most likely outcomes, in order: `refuted at stage 0` or `contradicted` (a refuted cell is the same kind of cell as a
verified one: a nearby name around a kinship word, and world 0 is mostly token distance, which the class already fixes);
then `downstream-suffices`, because 33 of 51 extras are wrong-endpoint relations that a filter on the proposal can remove
without touching geometry. Geometry has a claim only on missing bindings (16 of 73 erroneous items), and F is not
expected to recover many. If that is what the run shows, memory in this system belongs in the graph, acting on ERGT's
proposals, and the reader's geometry should stay the proposer. A real improvement of the reading itself would then need
the token states or the anchor context to change, which bounded edge feedback on a frozen identity-kernel reader cannot do.
