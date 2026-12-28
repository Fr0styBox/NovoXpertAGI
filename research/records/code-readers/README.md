# Earlier studies: can ERGT read program code?

Short answer so far: **no usable code reader exists.** These studies ran on 23 and 24 December 2026, before the brain studies. They are kept because the failures say what to avoid.

All readers here are new networks built on the geometric substrate of ERGT and trained on small sets of original synthetic Python. "Panel" means a fixed test set. Everything ran on one CPU machine.

| Folder | Question | Verdict as recorded |
|---|---|---|
| [seed-01](seed-01/README.md) | Can a small reader learn the graph of a duplicate filter? | Fit screen failed, no transfer, no edge benefit |
| [seed-02](seed-02/README.md) | Do abstract names and context fix it, and do edges help? | 84 of 120 in all six runs. Edge effect 0 and 0, inconclusive |
| [seed-brain-01](seed-brain-01/README.md) | What does the reader make of real teacher code? | 2 relations on 12 rows, none confirmed, no event admitted |
| [seed-brain-02](seed-brain-02/README.md) | Is there enough balanced material in that corpus? | 127 groups, almost all one polarity |
| [seed-brain-03](seed-brain-03/README.md) | Does one more update kind repair the balance? | Balanced, but not a fair test: a rule that ignores the condition matches 219 of 220 |
| [xr-round-01](xr-round-01/README.md) | Does varied training let the reader handle a new form of condition? | Screen failed in all four cells. A plain parser reads 199 of 200 real functions |
| [xr-control-01](xr-control-01/README.md) | Why does the reader miss the effect of a condition? | It outputs one constant effect: a failure to fit |
| [xr-head-01](xr-head-01/README.md) | Can a small readout recover the effect from frozen states? | Fits, 24 of 24 on the panel, but 0 usable bindings |
| [bridge-01](bridge-01/README.md) | Can a right relation reach a checked action? | Local bridge passed on these fixtures |
| [ai-review-01](ai-review-01/README.md) | Does the frozen reader use the branch? | No: 0 of 6 quartets. ERGT ties a trivial control |
| [induce-01](induce-01/README.md) | Do different answers lead to different lessons? | Success as defined in the brief. A simple rule does equally well |
| [live-fact-01](live-fact-01/README.md) | Does that lesson work in the live graph and the product? | Live graph: pass. Normal consumer: blocked, zero gain |
| [transfer-01](transfer-01/README.md) | Can one workspace give another a useful lesson? | Partial |
| [branch-reader-01](branch-reader-01/README.md) | Do induced edges carry a branch over distance? | Registered rules fire for edges, but position leaks and every arm fails decoys |
| [branch-reader-02](branch-reader-02/README.md) | The same without the shortcuts | Undertrained, no conclusion |
| [branch-reader-03](branch-reader-03/README.md) | The same with gap and counts balanced | Not trainable at this budget |

[shared-code](shared-code/README.md) holds the reader, generators and scorers that several studies use.

**Lesson for the next attempt.** Test every simple cue before training: position, counts, distance and update kind. In Branch Reader 01 the token gap modulo 6 predicted the label perfectly, and nobody saw it until later.

## Check the numbers

`python -B recount.py --check` recomputes the numbers of ten pages from the rows in their `results/` folders. `python -B rerun.py` runs Induce 01, Live Fact 01, Bridge 01 and Transfer 01 again from the stored readings of the reader and compares every result. Both work offline and need no model. `rerun.py` uses the application code of this repository, so it can also fail because that code has changed.
