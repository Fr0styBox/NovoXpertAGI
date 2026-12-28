# Exploratory probe, fixed before running. Motivated by the contrast result, so it is post hoc and not confirmatory.
Question: does the frozen reader's state separate then/else, given that its training never contained an else branch?
Data: original generated functions only. Quartet = operator x branch, one name set, a filler statements before and b after the update.
train: add only, 24 name sets, a,b in {0,1} (384 rows). near: 12 new name sets, same a,b (192). far: 12 new name sets, a=b=2 (48).
write, augment: 12 new name sets each, a=b=1 (48 each). fixture: the 24 contrast rows, already scored once, reported separately.
Endpoints: ORACLE condition and update spans from the generator. This tests representation, not end-to-end reading.
Head: mean-pool each span; 16 standardized principal components per span, fitted on train; features x, y and x*y (all pairs); ridge 1.0.
Arms, same head: ergt (diverse-A1 22201, final norm state); ergt2 (seed 22202); ergt_perm (edges permuted, refitted);
ergt_random (untrained, torch seed 0); window (one-hot tokens in +-3 window, the reader's own local reach, no ERGT).
Reading rule: branch information is attributed to ERGT edges only if ergt beats ergt_perm AND window by >= 10 points on far.
Shortcut ceiling: operator-only and branch-only are 50% by construction. An ordinary parser is 100% and is not at issue.
