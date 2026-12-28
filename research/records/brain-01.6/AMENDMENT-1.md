# Amendment 1 to PLAN-16 (written before any story, reading or score existed)

The frozen panel builder stopped at its own search limit (170 s, 228.8 s with drawing). Nothing was saved. The failed start stays in the ledger.
Replacement: `run/make16r.py`, the frozen `make16.py` with three textual changes (`make16r.diff`); the frozen file is untouched.
1. `exposed` skips repeated solves. Same decisions, same order. Checked against the frozen function on 70 stories and 6 slot pairs: identical lists (`eq16.py`).
2. The two pools were drawn once with the frozen functions and seed and kept (`prof16.py`). Both reached their size caps (900 and 700), not a time limit.
3. Search limit 230 s, and on timeout the twin pairs already found are kept and the missing ones reported, instead of losing everything.
Seed, roles, acceptance rules, orders, comparisons and scoring are unchanged. The search sees true relations only.
