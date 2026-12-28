# LEARN02 results (27 December 2026)

Verdicts follow the frozen PREREG.md. LEARN01's verdict ("partial", 50 of 68) is unchanged.

## Verdicts
| Question | Verdict | Numbers |
|---|---|---|
| Can the graph find a withheld rule by elimination over checked answers? | **Supported** | 84 of 86 needing decisions gained, 4 of 4 rules, 0 lost, 1 newly wrong of 560. Ceiling with gold relations 86 of 86 |
| Control: permuted answers | passed | A rule was admitted in 11.6% of 800 permuted runs (limit 15%); gold 12.4% |
| Harm | no wrong rule in the registered order, none in 800 orders | 1 wrong answer on a trap |
| Do the edge weights help? `ergt_identity` against the same model trained without them | **Better**, p = 0.029, each arm at its tuned setting (physics weight 0.1 against 0.5) | means .957 against .748; every checkpoint above every other |
| Journal against a plain list | equal | as expected |

LEARN01's two ways of asking on the same donors: 52 (its question rule) and 62 (frequency) of 86, each with wrong rules admitted. Naming the rule gives 84, so nothing was lost to learning.

## Against the other readers (secondary, not corrected)
| Reader | Mean gained share, four seeds | Against `ergt_identity` |
|---|---|---|
| `ergt_identity_noedge` | .714 .926 .872 .481 | primary comparison, above |
| `ergt` (neighbour transport) | .988 .964 .943 .988 | not compared with it. Better than `ergt_identity_noedge` and than `arm_b`, p = 0.029 each |
| `arm_a_s3`, Transformer with reading targets and answer head | .942 .939 .964 .939 | **no difference shown**, p = 0.37 |
| `arm_b`, Transformer with the same anchor reader | .215 .939 .321 .743 | no difference shown, p = 0.057; three of four seeds admit wrong rules in many orders |

## How far the edge result reaches
- When the rule is simply told, the levels are about .96 and .86. So about half of the .209 gap is reading the scored stories and half is learning.
- Two no-edge seeds (.714 and .481) make most of the gap. The other two reach .926 and .872, against .936 for the lowest seed with edges.
- Rival explanation: the no-edge model trains less stably at its setting. In the study's tuning runs (seed 21101), equal settings favour edges in three of four cases (.689/.647, .678/.634, .692/.641) and the no-edge model in one (.630/.672).
- `arm_a_s3` is equal, so "any accurate reader is enough" also fits these data.

## What this does not show
- ERGT is not shown to be better than Transformers. One Transformer reader does as well here.
- The graph adds storage, provenance and withdrawal, not accuracy.
- One rule was missing, the checker was perfect, and the rule was withheld from a table that contained it.
- Relation sequences that no file of the study has: 26 of 26 needing decisions gained, but only 3 for (mother, sister) and none for (son, daughter), so new sequences stay unresolved for those two.
- The story condition was chosen where ERGT was already known to read well.

## Check against the study's stored records (after the run)
`../review-reuse/crosscheck.json`: our reading path gives the stored graph verdict and the stored error counts on 1,000 of 1,000 readings (20 checkpoints, 25 stories each from panels t1 and t3). Before the run only the served checkpoint had been checked.
