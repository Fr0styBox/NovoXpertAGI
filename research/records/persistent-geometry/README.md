# Memory inside the geometry

**Verdict as recorded:** a stored geometry can be read in parts, updated and undone exactly. New evidence changed it in 30 of 30 cases and changed **no decision**. Recorded on 23 December 2026, before the brain studies.

**Question.** ERGT builds a weighted graph for each input. Can that graph be kept, extended and corrected instead of rebuilt? And does a correction reach the answer?

| Test, on the structured problem reader of ERGT | Result |
|---|---|
| Read a problem in regions and join them | Same facts and decision on 8 of 8. At 683 tokens peak memory fell from 785 to 276 MiB and CPU time by 35 to 37 %. At 123 tokens it was 148 % slower |
| Update one token instead of rebuilding | At 683 tokens a rebuild takes 3.7 to 6.1 times as long. 10 of 10 updates equalled a rebuild and 5 of 5 edits could be undone |
| New evidence about an old region | Edge weights and links changed in 30 of 30 cases, admitted facts in 0 and the decision in 0 |
| Memory of relations against memory of tokens | Relations separated 6 of 6 pairs of histories, tokens 0 of 6 |
| Bring stored knowledge back as a field inside the reader | 0 of 12 cases right with either memory: the reader abstained every time |
| Bring it back as stored events | 12 of 12 right |

**What it means.** A visible change of the geometry is not evidence of a better decision. Stored **events** carried knowledge back and stored fields did not. This is why the later design keeps events, rules and sources in a journal beside the reader. [Brain 01.1](../brain-01.1/README.md) asked the question again on kinship text, and a stored edge weight repaired nothing there either.

**How to read the numbers**
- Regional reading was slower at all 5 lengths from 105 to 221 tokens and faster at 363 and 683 tokens.
- The update gain is smaller on shorter inputs: at 185 and 363 tokens 2.3 to 4.7 times.
- The rebuild time includes a digest pass that the update time leaves out, which favours the update. The first build of the same problems, timed without that pass, gives 4.3 to 5.9. Each is a single run.
- The 30 cases are 10 problems in 3 states: evidence one, evidence two, and one replaced by two. The third equals the second in 10 of 10, as it should, so 20 states are distinct.
- 30 of 30 combined weights were the exact mean of old and new, and 30 of 30 equalled a repeated run.

**The first pilot**, the same day, read 6 of 6 problems in regions with the same graph, costs and decision. Its memory test was correct in 2 of 2 with the field and in 2 of 2 without it, so the field added nothing. 0 edge weights were combined, so that question stayed open for the main study. An earlier attempt ended with a worker error after 9 seconds: the run guard refused a log file. It is kept as `metrics-attempt-1.json`.

**Simulated.** Synthetic problems. The stored events came from an earlier reading of the missing facts and say nothing about discovery. **Limits.** Five to ten problems for each test, one trained reader, one machine. CPU times are medians of three runs, peaks and update times are single runs. The method is not in the application. It was not tested on a reader whose answers depend on the weights.

## Corrections
- An earlier summary, and [NOTE.md](NOTE.md) as recorded, said that a rebuild takes 3.5 to 5 times as long at 683 tokens. The rows give 3.7 to 6.1.
- This page said "eight problems, mostly one run each". That holds for the timing of regions only, which used three runs. The other tests have their own counts, above.
- This page said that regional reading is slower below about 220 tokens. It was still 4 % slower at 221. The change comes somewhere between 221 and 363.
- NOTE.md says that withdrawing evidence restores the old region exactly in 10 of 10, and that evidence from another scope has no effect in 10 of 10. In both cases the ledger returned no value, and the script then recorded "equal" **without running the reader again**. These two rows test the ledger, not the geometry. The undone edits in the table were measured with new readings.
- The digest pass in the rebuild time was not mentioned before.

## Files
- [NOTE.md](NOTE.md) and [NOTE-first-pilot.md](NOTE-first-pilot.md): the notes written after the runs.
- `results/`: the raw output, unchanged, with one entry for each problem. `e1` memory, `e2` new evidence (called E2 to E4 in the note), `e5` updates, `e6` time, `peak_*` memory of one process each. `first-pilot/` holds both attempts. Rows name a problem by split and row number. No problem text is included.
- `code/exp_v2.py`: the main study. `persistent_pilot.py`, `regions.py`, `field_memory.py` and `boundary.py` are the method, and `engine-hook.diff` is the small optional change to the engine file.
- `recount.py`: recomputes the numbers of this page.

**Edited for publication.** Local folders in `exp_v2.py` became environment variables, and the engine package got its public name in all imports. Two headers were shortened. The four modules are the same bytes as in the public ERGT repository (`experiments/persistent_geometry/modules/` at commit `2521e53`), under the same MIT licence. The computing steps were not changed.

**Not here.** The trained checkpoint, the problems, the engine itself, the stored snapshots and the run logs. The helpers `a3.py` (loads checkpoint and problems) and `winram.py` (reads the peak working set from Windows) came with the task kit of the pilot. The digest functions of `a3.py` are public in ERGT as `persistent_support.py`.

## Rerun
The numbers can be recomputed offline from the rows, with Python 3.10 or later:

```sh
cd research/records/persistent-geometry && python -B recount.py --check
```

The experiments cannot be run from this folder. They need a trained checkpoint, the development problems, the loader and an engine with the pilot's hook.
