# D3 Induce 01 (frozen before readings and before any requirement label)
Code: one keep-first filter on one field; same for both histories. Roles: 0 = the field in ERGT's predicted key, 1 and 2 = the other two row fields in fixed order (vendor, branch).
Histories: two hidden requirements in a separate oracle process. Inference sees answers to asked pairs only. The oracle is a synthetic teacher simulation.
Initial pairs: nothing differs; only role 0; roles 1 and 2. At most two new questions per history, chosen by the reference.
Runs: 2 histories x J seeds 22201, 22202. A renamed-field variant per seed and history.
Pass: four integrated runs give the evidence-dependent missing role, validated on fresh values and reversed order; all controls block; withdrawal and restart match a clean rebuild.
Baselines on the same answers: fixed template; ask each context alone; direct key comparison when the full requirement is given.
30 minutes, one worker, two threads, no training, no network.
