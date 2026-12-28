# Reading kinship text, one restored rule, and Test 2 (clean summary)

**Verdicts as recorded.** Edge weights help this reader: **useful by the registered test**. Better robustness to distracting sentences: **not shown**. One restored rule helps other stories, **but the registered run of that study failed**. A lesson found by structure crosses domains: **seen, underpowered**. Recorded on 24 December 2026.

This page is a summary written for publication. The original notes are not here, because they mix results with material that is not public. Test 2 has its protocol, code and rows, and the restored rule has its totals. The reader and its training belong to ERGT, a separate public project: see [reader-port.md](../../../docs/specifications/reader-port.md).

## 1. Do the edges help reading?
**Question.** Short stories state family relations between marked people. A reader extracts the relations and one shared exact solver answers. Does the reader need the edge weights that ERGT computes?

| Reader, 4 seeds each, stories of 5 to 12 relations in unseen wording | Right answers |
|---|---:|
| ERGT with neighbour transport | 0.949 |
| ERGT | 0.903 |
| ERGT trained without edge weights | 0.787 |
| Transformer reader with the same solver | 0.774 |

The difference of 0.116 between the second and third row is positive in all four seeds.

**Limits.** Synthetic stories, one task family, marked names and known rules. The version without edges was also trained with a different regularization weight, so the gap is **not a pure edge effect**. [LEARN02](../learn02/README.md) later found one Transformer reader, trained with reading targets, that does as well as ERGT for learning rules.

## 2. One restored rule
**Question.** One rule is removed from the solver and put back after one donor story. Do other stories profit?

**Result.** The registered run failed: the donor story had been misread, so its lesson was empty. In a later run, labelled as post hoc, the restored rule made 84 to 91 more of 700 stories right per ERGT seed, with 0 to 3 more wrong acceptances. Withdrawal returned 8,400 of 8,400 decisions exactly. On 70 stories in unseen wording 65 to 68 became right, from none. Following the failed derivation named the missing rule in 43.6 % of changed decisions, a simple frequency rule in 49.7 %.

**Limits.** A known rule was looked up again and not discovered. [LEARN01](../learn01/README.md) and [LEARN02](../learn02/README.md) are the follow-up.

## 3. Test 2: can a lesson cross domains?
**Question.** A lesson is stored with the graph structure in which it applies. Is it found again in reports about other things, where no word matches?

**Result.** On 300 invented device reports with new nouns, wrong acceptances fell from 173 to between 67 and 83 with the ERGT reader, and to between 100 and 105 with a Transformer reader. Right answers moved from 127 to 131 or 132, and to between 134 and 147. Finding lessons by shared words never fired there. On unseen phrasing both readers collapsed: 2 to 3 exact graphs of 300 on unseen phrasing, and wrong acceptances there stay at 166 to 182, against 186 without a lesson.

**Limits.** Most of the gain is abstaining, not answering. The teaching was simulated. Both readers read their own training domain far below the line set beforehand (14 to 23 exact graphs of 300, 240 needed), so **the comparison of readers cannot be decided**. In the training domain word overlap did work, on 289 of 300 reports. The protocol also asked whether a **refined** lesson, which abstains after a counter reset, does better than the first one. That is not shown: the refined lesson gave the same decision as the first one in all 7,200 cases, because no reader reported a reset where it would have changed the answer.

## Corrections
- This page did not say that the comparison of the first and the refined lesson, the third registered contrast of Test 2, showed no difference at all. Found while the rows were prepared for publication.

## Files
- `test-2/PROTOCOL_T2_FROZEN.md` and `PROTOCOL_T2_AMENDMENT.md`: plan and amendment, byte for byte, with their digests in `PROTOCOL_T2.sha256`.
- `test-2/runs/`: one file for each of six trained readers, with one row for each of 1,200 reports: reference, the decision of five arms, and whether the graph was exact. `NAIVE` uses no lesson, `v1` and `v2` are the first and the refined lesson, `STRUCT` finds it by structure and `LEX` by shared words, `v2_GOLD` uses the true graph.
- `test-2/t2.py`: generator, training and scoring. All reports are invented and made by this script. `analyse_t2.py` makes `t2_summary.json`.
- `one-rule/totals.json`: totals of section 2 for each reader and seed. `gap` is the solver without the rule, `lesson` the solver with the restored one. `T` follows the failed derivation, `H` is the frequency rule.
- `recount.py`: recomputes the numbers of sections 2 and 3.

**Not here.** The rows of section 2 hold relation words and derive from CLUTRR stories. The rows of section 1 belong to the ERGT study. The trained readers are not published.

## Rerun
```sh
cd research/records/kinship-reading && python -B recount.py --check
```

The experiments cannot be run from here. `t2.py` needs the text reader of the ERGT study and word vectors.
