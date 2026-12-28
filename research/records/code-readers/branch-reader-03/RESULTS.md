# Branch Reader 03 | final result, 2026-12-24: not trainable at this budget
Two fits completed, 700 steps each. The registered validity rule needs 90% on near rows; E-23401 reached 66/128 (51.6%). As planned, the order-only control was not trained and E-sup-23401 ran as a diagnostic. There is no comparison of edges with order.

| Fit | near | inter (d=4) | extra (d=6) | Condition head | Branch head |
|---|---|---|---|---|---|
| E-23401, induced edges | 66/128 (51.6%) | 97/192 (50.5%) | 90/192 (46.9%) | 100% | 50.0% on every panel |
| E-sup-23401, plus pointing supervision | 53/128 (41.4%) | 71/192 (37.0%) | 67/192 (34.9%) | 100% | 50.0% on every panel |

Octet rows only. A separate recount from the saved predictions gives the same numbers.

**Reading.** Both fits read the condition and neither read the branch: about half right is what knowing the condition and guessing the branch gives. With position and count cues removed, the reader did not learn the branch in 700 steps. Direct supervision did move the edges (the governing marker ranked first on 40.6, 45.8 and 39.1% of rows, against 17.2, 22.9 and 18.2% without it), but the branch answer did not improve.

**Limits.** One seed per fit. The main loss was still falling at step 700, so a longer run could learn more. This is not evidence that ERGT cannot read scope, and it says nothing about edges against order. It does not explain BR01 or BR02; it only shows that this reader does not learn the task once the known shortcuts are closed, at this budget.

**Stop rule.** Section 4 of the proposal applies: E was invalid for the second time. No further fit of this design. Scope of control stays in code. Reopen only with a changed mechanism (two hops, stacked context).

**Time.** 84.6 minutes of the 150 allowed by the owner, preparation included. The ceiling was raised from 58 minutes at step 150 to 200 of the first fit, before any panel prediction existed. Under the old ceiling the diagnostic fit would not have finished.
