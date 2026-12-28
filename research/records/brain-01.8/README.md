# Brain 01.8: reread the fact or repair the rule?

**Verdict as recorded: inconclusive.** Only 2 of 4 pairs were informative and 3 were needed. It would not have passed with more, because the combined readout D turned one right answer wrong. Nothing is promoted. Run on 28 December 2026.

**Question.** When is a wrong answer the fault of a misread fact, and when of a wrong rule? Can better ways of choosing among the links that were read help?

**Result in plain words.**
- In 8 of 10 mixed lessons the first question could only test the rule that was already right, so the wrong one stayed.
- Keeping a value because it was "not refuted" is unsafe: with two wrong rules, arm E+ served 70 wrong answers and R 6.
- New readouts gave tiny gains. Readout B moved 3 answers from wrong to right with true rules, S moved 4.
- J gave the cleanest graph and no better answers.
- Harm under a shared wrong checker stays **unresolved**.

**Simulated.** Replies, checker errors and the "perfect reread". Synthetic families, one reader seed. All answers were shadow answers.

## Files
- [NOTE.md](NOTE.md), as delivered. Read it with the [corrections](corrections/README.md): the note says that B and S lost no right answer, and one case contradicts that. The [internal review](corrections/2026-12-28-REVIEW-01-8.md) adds experiments made after the result. They are not part of the frozen verdict. The review recommended keeping the results private until a fresh check. The project later decided to publish them, with the verdict unchanged.
- [results/decision.json](results/decision.json): the frozen rule applied. [results/](results/): metrics, checks and end-to-end runs.
- [PLAN-18.md](PLAN-18.md), byte for byte as frozen. `run/FROZEN.json` was written at 04:13:24. `run/FROZEN-CHECK.json`, at 04:24:29, compared 54 files and found 0 changed.
- [ACCOUNTING.md](ACCOUNTING.md), `CLOCK-RECEIPT.json` and [LEDGER.jsonl](LEDGER.jsonl): time used, also after the cap was lifted.
- `run/`: the code as it ran. `review/`: recount and second solver. `kit/readout_tools.py`: the readout rules. `export/`: the portable replay.

## Rerun
Not possible from this folder alone. `export/replay.py` recomputes the decision chain without a model, but needs the complete return, whose digest is in [DATA.md](../DATA.md).
