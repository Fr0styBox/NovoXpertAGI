# Clock and accounting

- `LEDGER.jsonl` is the timer's own record: every start, stop, failure and helper run.
- `CLOCK-RECEIPT.json` sums its 45 entries: 2,301.3 seconds in total, 1,500.0 until the cap and 801.3 after the owner lifted the cap.
- `clock.py` is the timer with the cap. `clock_after.py` is the same timer without it.
- Results, reviews and the recount were finished before the cap. The later entries are replays and packing and changed no result.
- Not in these figures: about 130 seconds in which a recount process waited on standard input, and one short summary command. Peak memory and CPU time were not measured.
