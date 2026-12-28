# Brain 01.3: what should one fallible check buy?

**Verdicts as recorded.** Value of the YES/NO probe over a simple proof order: **unresolved** at the primary budget. A fixed reserve of checks for graph health (Mix): **not supported**. Paying for a second check (T2): **does not pay**. Run on 27 December 2026.

**Question.** A checker is wrong 5 % of the time. Should a check help the present answer, protect the graph for later questions, or be repeated?

**Result in plain words.** With 25 checks per 200 stories T has 8.5 more right answers than H. But W, which only asks about claims in the proof of the answer, has 1.3 more than T and a cleaner graph. The probe finds claims that matter and not claims that are false.

**Simulated.** The checker and its errors. Synthetic stories. Ten replicas share the same 400 stories, so no p-values are given.

**A repaired mistake.** The first scoring of the hidden questions Q2 and Q3 read the wrong pairs of people. Both scorings are kept: [the wrong one](results/score-FIRST-WRONG-misindexed.txt) and [the repaired one](results/score.txt). Q1, graph and cost values are identical in both.

## Files
- [NOTE.md](NOTE.md). Two relation words in its examples were replaced. [results/metrics.json](results/metrics.json) and [results/FIELDS.md](results/FIELDS.md), which describes the row files listed in [DATA.md](../DATA.md).
- [PLAN-13.md](PLAN-13.md), byte for byte as frozen, hash in `run/FROZEN.json`.
- `run/`: the code, with `remap.py` and `rescore.py` for the repair. `review/`: the recount. `kit/`: helper rules with tests.

## Rerun
From `kit/`: `python -B test_pilot.py` runs offline. Recomputing the scores needs the row files in [DATA.md](../DATA.md). A new reading needs the ERGT engine and its checkpoint.
