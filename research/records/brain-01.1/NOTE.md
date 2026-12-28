# Brain 01.1 return

27 December 2026. Counts only, no stories, weights or paths. Details in `metrics.json`.

## Result first

The memory loop works as software. The geometric feedback in it did not help. The first broken link is between the changed edge and the relation: the edge weight and the pointer score move, the chosen endpoint does not.

| Test | Status | What happened |
|---|---|---|
| T1 identity | pass | Old engine, hook off, empty snapshot and wrong scope all give the same reading. A deliberate probe changes one cell and the pointer score by 1.33, so the path is live |
| T2 utility gate | fail | 3 of 4 calibration cases exposed, 0 bindings repaired, 0 harmed. Ticket `unproven`, U = 0. Not retried |
| T3 C against D against E | inconclusive for E | E never moved a cell. D moved a cell in 3 of 6 cases. All links and all answers are identical in the three arms |
| T4 error amplification | pass | 1,000 repeats: drift 0. 100 copies: one root. Details below |
| T5 withdrawal and restart | pass | Details below |

What stayed synthetic: the active tickets and the invented donor weights in T4 and T5, always in a scratch scope. The real gate never opened.

## T2 and T3

Three donors with separate families gave Q = 0.6. The one pattern was chosen on 500 separate development stories because the reader often errs near it, a choice that favours E. In calibration the reader made 12 false relations and missed none. None of the 12 touched the cell the pattern may change. A memory keyed to one cell cannot repair an error elsewhere.

Sealed cases, each arm:

| | C | D | E |
|---|---:|---:|---:|
| Supported answers correct | 2 of 5 | 2 of 5 | 2 of 5 |
| Supported, wrong or abstained | 2 and 1 | 2 and 1 | 2 and 1 |
| Unsupported accepted | 1 of 1 | 1 of 1 | 1 of 1 |
| Cases with a changed cell | 0 | 3 | 0 |

All paired gains, losses, new wrong acceptances and link changes are 0 (0.0 percentage points). One unsupported case was accepted in every arm. That weakness belongs to the reader and stays open. These cases sit on a difficult pattern on purpose, so 2 of 5 is not the reader's general accuracy.

## T4

- Drift over 1,000 repeats: 0 for D and E, both exposed, with invented donor weights. The kit's deliberate misuse drifts from 0.400 to 0.495, so the check can see drift.
- 100 renamed copies: one root, no quorum. A reading helped by the memory, and its child, are refused as evidence.
- A disputed check, or opposed weights, stops the feedback in D and E and records an open question in the graph.
- A teacher's extra edge stays a proposal. The teacher may not check itself.
- Two sources that share one mistake pass the provenance check. Their full effect was measured: one cell moved to the bound in D, half of that in E, in both directions and in two cases. No link and no answer changed. A quarantine then stopped it, also after reopening.
- D caused 0 harms, so the prevented fraction is undefined. This is not evidence of protection. It shows that the lever is too weak at this place to help or to hurt.

## T5

One withdrawal disabled the old ticket at once. Replaying the withdrawn evidence or episode was refused. The withdrawn donor's relations disappeared, the other two donors' 24 stayed, and two roots remained eligible, still without a valid ticket. After a second withdrawal the pattern fell below quorum. Reopened state equal, rebuild with 0 mismatches, for the real and the scratch scope. A fresh command gave the raw reading.

Known strictness: a withdrawal expires every ticket of the owner, more than necessary.

## Our own added arms

The owner asked us to test our corrections too. Separate stories, frozen first, 800 teaching, 100 calibration, 900 scored, two primary tests at 0.025 each.

- **F, contrast rule.** Learn which weights go with right and wrong bindings, over coarse place classes, and push away from the wrong side.
- **G, contradiction-driven rereading.** The graph flags a relation whose inverse is missing or incompatible. Only that anchor is read again with a 0.20 step in four cells. The new reading stays only if contradictions fall and nothing unflagged is lost.

Arm C had 469 false and 132 missing relations in the 900 stories.

| Arm | Stories better / worse | False removed / added | True recovered / lost | Answers gained / lost |
|---|---:|---:|---:|---:|
| F | 0 / 1 | 0 / 1 | 0 / 0 | 0 / 0 |
| G, reread | 80 / 6 | 83 / 6 | 7 / 0 | 3 / 3 |
| G control, random unflagged anchors | 7 / 0 | 6 / 0 | 1 / 0 | 0 / 0 |
| G control, delete flagged relations | 200 / 47 | 305 / 0 | 0 / 100 | 7 / 23 |
| G control, add missing inverses | 47 / 200 | 26 / 279 | 74 / 26 | 19 / 30 |

- F is **contradicted** under the rule written before the run, but it was close to a null test. Only one of 16 place classes had enough teaching errors, and its largest step was about 0.04 of the allowed 0.20. It changed cells in all 900 stories and one relation, for the worse. Read it as "this statistic has no power", not as a test of geometry.
- G is **graph suffices** under the rule written before the run. Deleting the flagged relations beats rereading on net relation count (146 stories to 56), so geometry is not shown to be necessary.
- Seen in the same table, and not the preregistered verdict: G lost no true relation and passed the harm limits. Deletion lost 100 true relations and 23 correct answers and failed them.
- G did not improve answers. Its six added false relations carry no flag, and 9 of the 53 stories it cleared of flags are still wrong. So rereading can hide an error from the graph.
- The random control for G is weak: unflagged relations are 1.0 percent false against 75 percent of the flagged ones, and its acceptance rule is different. It does not prove that the chosen place matters.

**The flag itself is the best result.** 405 of 16,537 relations were flagged and 305 of them were false: precision 75 percent, recall 65 percent (305 of 469). Every one of the 281 flagged stories contained a reading error. The flags covered 18 of the 20 wrong answers. 164 false relations were consistent in both directions and invisible to the graph.

A second reviewer agent recounted all arms with separate code and found no mismatch. This is an internal check, not independent evidence.

## What we conclude

1. One remembered weight at one place, in steps up to 0.20, repaired nothing and harmed nothing here, even when the weights were invented to be wrong. Please do not enlarge the bound on these cases.
2. Steps of the same size in four cells, at a place the graph itself doubts, do change the reading and mostly for the better. The memory should choose *where to read again* or *what to ask*, not *what weight to use*.
3. Limits: synthetic kinship, one reader seed, one bound, a perfect checker, our own tests. No claim beyond this panel.

## Proposed next experiment: the ask budget

Goal: the brain knows which few of its beliefs to question. A yes/no checker, a fresh frozen panel, and the same number of questions Q in every arm, where Q is the number of flags left after rereading.

| Arm | What it does |
|---|---|
| A | flag, reread, ask about what stays flagged |
| B | flag, ask Q flags, no rereading |
| M, matched control | ask about the Q relations with the smallest reader margin |
| Random | floor only |

- Rereading is dropped if A does not beat B on remaining errors, or leaves more unflagged false relations.
- The graph claim fails if M does at least as well as B.

Calculated from the finished outputs, not a new run: asking about all 405 flags would leave 164 false and 32 missing relations, with 812 stories free of reading errors against 572 before. Rereading first needs 309 questions and leaves 176 false and 807 such stories. So rereading saves questions but may cost some quality. This panel suggested the experiment, so it cannot also confirm it.

## Identity, cost, restart

- Engine `f80be39` (parent `09379dc`), application `b4a83ab` (parent `dbd1dd0`), both local branches, not pushed. NT3 reader, seed 21101, frozen, no training. Manifest digests in `metrics.json`. Original C and D paths, the live engine home and the study package are untouched.
- Application tests 366 pass, 0 fail (341 before). Engine checks pass. One old engine test fails as expected because it pins the exact list of source files; it was not edited.
- Numerical time: supplement 26.4 minutes of 30, including builder checks, rehearsal and pattern choice. Added arms 20 minutes, earlier probes 5. Total 51.4 of 90. Peak memory was not measured. Teacher calls: none by design. Network calls: none.
- Rehearsal used other cases and found one fault in our script for G before the freeze. One slow test was split into three processes.
- Amendments, all before the freeze, are listed in the plan. The main ones are the reader's own typed solver in every arm, the pattern chosen on development stories, and 500 extra teaching stories for F.
- Rollback: `--experience off` is the default. The live home does not contain the hook.

Commands, paths anonymized. Each stage refuses a second run:

```
v3.py read kinship_text --text-file STORY --source ID --gender NAME=SEX ... --question A B --world W --scope S --experience off|observe|D|E --episode ID --role ROLE --group FAMILY
v3.py check-binding | evidence | snapshot | ticket | gate | withdraw | rebuild --verify   (--world W --scope S)
run_e.py freeze | t1 | donors | calibrate | t3 | t4 a | t4 b | t4 c | t5
fg.py freeze | donors | calibration | scored SECONDS | score
```

Nothing is blocked. No restart is needed.
