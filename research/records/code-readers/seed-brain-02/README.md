# Seed Brain 02 (clean summary)

**Verdict as recorded:** 127 independent groups contain a direct guarded update, but the labels are almost all one polarity.

This page is a summary written for publication. The original files also describe review material and are not published.

**Question.** Does the corpus of [Seed Brain 01](../seed-brain-01/README.md) hold enough balanced examples of "a test guards an update" to train a reader?

**Result.** 145 rows in 127 groups match directly. In 126 groups the tested item is absent when the update runs, and in 1 it is present. A reader could score well by always answering "absent".

| Direct relation | Rows | Groups |
|---|---:|---:|
| Add member, item absent | 24 | 22 |
| Add member, item present | 0 | 0 |
| Write key, item absent | 121 | 106 |
| Write key, item present | 1 | 1 |

**Limits.** Matches by name and syntax, in one keyword signal of one shard. No label was reviewed. Static analysis only.

**Correction.** The original note said that one row holds both kinds. [Seed Brain 03](../seed-brain-03/README.md) corrected this to 0 rows and 1 group.

**Files.** `results/counts.json` has the counts of every pattern, by row and by group. No code and no row is included. **Check.** `python -B ../recount.py --check` recomputes the numbers of this page from the rows.

**Rerun.** Not possible from here.
