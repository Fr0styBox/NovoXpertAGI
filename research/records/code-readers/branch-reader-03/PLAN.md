# Branch Reader 03 | plan, prepared 2026-12-24, no fit run
**Question.** With gap, counts and marker order made uninformative, does the ERGT encoder read which branch of the target condition governs an update at unseen filler distances, and does the induced edge tensor do so better than an order-only sum?
Parent: plans/BRANCH-READER-03-PROPOSAL.md. One seed per arm, so every outcome is provisional.

**Data.** `def f(s, t, c, k)`, three `if` blocks per octet row: outer P, inner Q, closed decoy V. X: update in Q's `then`, Q in P's `else`. Y: update in Q's `else`, Q in P's `then`. The branch changes only by swapping which of P and Q is the target, so all code outside the two conditions is identical. d = fillers between the innermost marker and the update; an outer target is one filler and one header farther. Train 5,600 rows, d in {1,2,3,5}. near 16 groups (4 per seen d), inter d=4 and extra d=6, 24 groups each; a group is 8 octet and 2 `none` rows. Every `none` row copies the gap of an octet row with the same condition form.

**Arms** (from scratch, 700 steps, batch 8, loss and penalty weight of BR02): E induced edges; D order-only; E-sup = E plus 0.5 x cross-entropy pulling each update token's summed edge strength to its governing marker (octet rows only). E-sup is a capacity test, not evidence of self-organised geometry.

**Gates** (gates.json): G1 labels, range, tokenization; G3 untrained locality; G4 no exact test sequence in training; gap gate and branch-cue gate, both <= 65% on train and every panel. The gap gate uses balanced accuracy, because 80% of rows are octet rows, and must hold for a cut fitted on train and for the best cut on the panel itself.

**Order and stops.** E-23401. Near below 90: E is not trainable at this budget, D is not run, and E-sup-23401 runs if it fits, as a diagnostic only. Otherwise D-23401. Then E-23402 if E reached 75 on inter or extra, otherwise E-sup-23401. A non-finite fit is not repeated.

**Decision rules** (score3.py). The proposal's, with these readings: "inter and extra < 60" means both; E-sup must reach 75 on both, or stay below 60 on both, else inconclusive, and needs near >= 90; near d=3 below 85 with both panels below 60 is inconclusive; 60 to 75 is inconclusive; E - D is judged per panel and only where E >= 75. "Induced" is printed only if the trained-model G3 passes for E and D. Section 4 stop conditions are printed when met.

**Ceiling.** 58 minutes in spent.json, preparation included. A fit starts only if its projected time fits. Drop order: test panels to 16 groups for all arms, then fit 3. Checkpoint every 50 steps; a restart resumes and never resets the ledger.

**Decided here, not in the proposal**
1. S0 to S3 are replaced by X and Y with V inside the path or before P. In S0 to S3 counts give the branch away whatever the decoys are: target `else` always moves from after to before the update.
2. The `for` line and the key assignment are gone from the function, to fit three blocks and d=6 into 128 tokens.
3. This task is harder than BR02: near is no longer solvable by counting, so the 90% line is more likely to be missed. A miss then says "not trainable at this budget", nothing about scope.
4. In tokens, inter and extra gaps lie mostly inside the training range. Only the filler count is unseen.
5. A single number still finds half of the `none` rows (condition depth minus update depth). This follows from what `after` means.
6. Two numbers together still give the branch at about 75% (`else` minus `if` between condition and update). E at 75 to 80 is therefore not proof of scope. D can use the same cue, so E - D matters more than the 75 line.

**BR02 checks 1 to 4** (checks_br02.json, forward only). Fresh training-distribution rows: 77.1% overall, 50.0% at d=3, so the task was not learned even in distribution. At far gaps, class-balanced training rows are 75% `none`, and most far errors are abstentions. The governing marker ranks 2.5 of about 3.5 markers (chance 2.25), and cutting all marker edges changes nothing: the reader never pointed at markers. Shortening far rows to d=3 lifts `then` from 58 to 98% and leaves `else` at 0%.

**Budget fact.** 18.9 minutes are spent. Two fits of about 16 minutes fit under 58, the third does not, so the driver will log it as not started. If E misses 90 on near, E-sup is never run, although it would be the informative arm. **Reviewer decision, 24 December 2026, before any fit:** accept two fits within 58 minutes. If E misses 90, use the remaining time for E-sup. It cannot support a claim about induced edges or scope, and the experiment still counts as invalid under section 4. The data changes and rule readings above are accepted.

**Start** (after review): `cd <WORK>\NovoXpertAGI-Lead\work\branch03`, then
`<PYTHON> -B run_all3.py --freeze` (reviewer, once), then
`<PYTHON> -B run_all3.py`

**Amendment, 24 December 2026, about 20:06Z.** The owner asked for more time so that the tests can finish. The ceiling goes from 58 to 150 minutes, everything already spent included. At that moment E-23401 was at step 150 to 200 on a busy server; only its training loss and training-batch accuracy had been seen, no panel prediction existed. The fit continues from its saved checkpoint. Data, gates, arms, order, stops, steps and decision rules are unchanged. The earlier plan, driver and hashes are kept as `PLAN-58min.txt`, `run_all3.58min.txt` and `FROZEN-58min.sha256`.
