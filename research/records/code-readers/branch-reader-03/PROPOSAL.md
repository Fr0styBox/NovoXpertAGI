# Branch Reader 03 | proposal, not authorised
Adviser plan written after Branch Reader 02 stopped. Nothing was run for it. Sources: BR02 plan and amendments, work/branch02, work/verify02, BR01 RESULTS.

## 1. What the one BR02 fit allows
- **Registered outcome:** "undertrained, no conclusion". E-22401 near 85.9% < 90. No control, one seed, no verdict.
- **Descriptive only:** the condition head is 100% on all panels. Near accuracy falls inside the trained range (d=1 100%, d=2 77%, d=3 56%; S0-else 2/16). Far errors are 160 abstentions against 20 sign errors, so the model answers `none`, it does not flip the branch.
- **Not allowed:** "ERGT cannot read scope", "edges do not help", any comparison of far 29.7% with BR01's 88/81% (different task).
- **BR01:** neither confirmed nor refuted. Its E - D gap (29.5, 13.3) stands as measured, but only as "the edge readout carried some cue across distance better than an order sum". Gap modulo 6, leaked positions and one signature leave "scope" unsupported.

## 2. Likely causes, ranked, with the cheapest check
1. **Long gap learned as `none`.** In training only `after`/`other` rows put the update far from the condition, so far `else` rows look like them (else 0/128, branch head 26%, below chance). *Data only:* condition-to-update token gap by class, train against far; confusion matrix of `y` and `main` from the saved pred-far.jsonl.
2. **Undertrained.** Loss still falling at step 350, decay with d on near. *Forward only:* saved model on 64 fresh training-distribution groups, by d and branch; slope of the last 100 steps in train_log.json.
3. **One-hop pooled readout cannot single out the governing marker** (far S1-then 1/32). *Forward only:* rank of the governing marker among all marker tokens by edge weight from the update tokens; marker against filler knockout on correctly solved near rows.
4. **Unseen relative offsets.** *Forward only:* far rows with fillers deleted down to d=3; recovery to the near level isolates distance.
5. **Label convention** (dead updates): novel only, replay passes. Low.

Checks 1-4 cost about 6 minutes and come before the BR03 freeze.

## 3. Recommended experiment (one hour)
**Data** (new seeds, new panels; the BR02 panels are spent).
- Train d in {1,2,3,5}. Panels: near (seen d, 16 groups), **inter** d=4 and **extra** d=6 (24 groups each). Novel is dropped.
- `after`/`other` gaps are redrawn so that gap alone does not separate `none` from octet rows.

**Gates, data only, before any fit.**
- G1, G3, G4 as in BR02.
- **Gap gate:** a threshold on the condition-to-update gap predicts `none` against octet at <= 65% on train and on each panel.
- **Branch-cue gate:** a linear model on counts of `if`, `else`, `pass` and tokens before and after the update, with marker order, fitted on training rows, predicts the branch at <= 65% on every panel (89-94% in BR02). D sums earlier tokens and so can count. If it fails, E - D is not interpretable; fix the generator first, for example by balancing decoy placement across the branches.

**Fits** (from scratch, batch 8, **700 steps**, same loss and penalty weight, about 15.5 min each with evaluation).
1. E-s1. Near < 90: stop.
2. D-s1, always.
3. If E-s1 >= 75 on a test panel: E-s2. Otherwise **E-sup-s1**: E plus an auxiliary loss making each update token's strongest edge point to its governing marker. A capacity test of the edge tensor, not evidence of self-organised geometry.

Every fit reports the pointing rank of check 3 and saves optimiser state.

**Budget.** Gates 4 min, fits 47 min, ceiling 58. A fit does not start if it would pass 58. Drop order: test panels to 16 groups, then fit 3.

**Decision rules** (one seed per arm, so every outcome is provisional).
- E near < 90 after 700 steps: "not trainable at this budget". Second failure, section 4 applies.
- E valid, near d=3 >= 85, inter and extra < 60: scope is not carried across distance by the unsupervised readout. Then E-sup >= 75 means the tensor can carry it and the training signal is the gap; E-sup < 60 is a mechanism limit of one-hop edges.
- Inter >= 75 and extra < 60: an extrapolation limit, not a scope limit.
- E >= 75 with both gates passed: E - D >= 10 "edge readout ahead"; inside +-10 "unresolved"; D ahead by 10 "order-only better". The wording "induced" needs the trained-model G3 of amendment 3.

**Continuing E-22401 is rejected:** the registered rule stopped it, its panels have been read, the optimiser state was not saved and D has no matching checkpoint. The saved model is for the forward-only checks only.

## 4. When to leave control scope in code
Stop reruns after BR03 if any holds: E invalid again; E valid but below 60 with E-sup below 60; E - D unresolved with both gates passed. Reopen only with a changed mechanism (two hops, stacked context).

