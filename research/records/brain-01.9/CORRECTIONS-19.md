# Corrections and notes after the freeze of Brain 01.9
Frozen files (33) are unchanged unless a line below says so. "Main result" means anything computed from the sealed panel's references.

| Time (28 Dec 2026) | What | Which data were visible | Consequence |
|---|---|---|---|
| 11:49 | `proofs19.py` (record only, not frozen, no score) named a row type with a word that is also in the private vocabulary. The export replaced it by its alias, so the trial package would have revealed one entry of the private word map. The trial package was never sent. Label renamed, `kind` excluded from aliasing, and the packing scan now looks for aliases in label fields. | Development only | None for any result; trial package rebuilt and replayed |
| 11:58 | Proof rows listed at most four candidates; candidates of equal cost are in word order, which differs under aliases. All candidates are now kept and the replay compares them as a set. | Development only | Record only, answers equal |
| 11:49 | The same script dropped repeated held-out proofs only inside one part, so its row count depended on the number of parts. Parts now hold whole episodes. | Development only | Same rows for any number of parts |
| 13:45 | The recount found that `decision.json` prints "no gain shown" without the plan's own qualifier (section 7): with fewer than 4 pairs that can differ, the comparison is uninformative. Only 2 of 11 pairs had a third question. The machine file is kept as produced; NOTE and message carry the qualifier. An interim message to the owner had called the result more conclusive than 01.8; that was too strong and is corrected in the summary. | Main result known | Reading only, no number changes |
| 13:45 | The plan names 12 challenge pairs, the generator filled 11 pairs (22 episodes). Two units were not filled and none was added. | Main result known | Threshold of 8 pairs is met |
| 13:45 | `lock_score.sh` (order of the steps) was written after the freeze and `kinship.py` of the reader package is not in the list of 33 frozen files. | Main result known | Recount with its own solver shows 0 differences |
| 14:20 | The first complete replay of the finished package reported a difference in the metrics file. Cause: one number of the file (a secondary arm of route 21101-A) differed by 1e-9, because both sides were rounded to nine decimals before the comparison. The replay now compares numbers with a tolerance of 2e-9; words and structure must still be equal. | Main result known | Replay script only, no result changed; first log kept as `main/replay.txt`, the complete replay was run again |

**14:25, usage log.** Eight rows of `records/USAGE.jsonl` held local folder names in the command text. They now read `<local>`. No number changed and nothing was rerun.
