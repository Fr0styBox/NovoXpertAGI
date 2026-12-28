# Seed Brain 03 (clean summary)

**Verdict as recorded:** adding `augment_key` balances the labels but does not make the data a fair test.

This page is a summary written for publication. The original files also describe review material and are not published.

**Question.** Does one more update kind, such as `d[k] += 1`, repair the one-sided labels of [Seed Brain 02](../seed-brain-02/README.md)?

**Result.** The union has 220 direct pairs in 127 groups. The new kind adds 67 pairs and no new group.

| Fixed prediction | Pairs matched | Groups with every pair matched |
|---|---:|---:|
| Always absent | 152 of 220 (69.1 %) | 71 of 127 |
| By update kind only, ignoring the condition | 219 of 220 (99.5 %) | 126 of 127 |

A reader could score almost perfectly without learning what the guard does. Contrasts within one update kind are needed.

**Limits.** This is agreement with syntax and not model accuracy. One keyword signal of one shard. No training, inference or execution.

**Files.** `results/counts.json` has the counts with and without the new kind. No code and no row is included. **Check.** `python -B ../recount.py --check` recomputes the numbers of this page from the rows.

**Rerun.** Not possible from here.
