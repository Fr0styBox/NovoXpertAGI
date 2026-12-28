# Branch Reader 01 | preregistered plan (frozen before any fit)

**Question.** Trained natively on original synthetic Python, does an ERGT encoder learn that a condition's effect is the joint product of operator, negation and branch, hold this at unseen distances, and do its induced edges contribute?
Falsifier of the edge claim: the no-edge arm, or an order-only control, matches the edge arm at unseen distances.

## 1. Design choice
Primary is **given endpoints, native training**: the encoder (substrate + contextual state `h`) is trained from scratch with a small pair head on the gold condition and update spans. The full span+pointer reader costs 1.0 s/step and needed 1,400-2,500 s per fit; a grid does not fit and would end "no arm passes familiar distances". End-to-end endpoint finding is a separate, already failing link and is **not** tested here.

## 2. Generator (`work/branch01/gen_branch.py`, new; pure string templates, never executes rows)
Skeleton as in `<WORK>/aireview01/work/probe.py` `make()`: `def f(xs, s, c):` / `for x in xs:` / `k = x['z']` / `if COND:` then-body / `else:` else-body / `return s`.
- COND, 4 forms: `k in s`, `k not in s`, `not (k in s)`, `not (k not in s)` (operator x negation).
- Branch: update in then-body or else-body. The other body is `pass`-terminated.
- Update kind: `s.add(k)`, `s[k] = 1` (train); `s[k] += 1` (held out, secondary).
- Filler: `c = c + 1` (train); `c += 1` (held out, secondary).
- Distance `d` = filler statements between the `if` line and the update. Then-row: `d` fillers, update, `b` fillers, else-body `pass`. Else-row: then-body `p` fillers, else-body `d-p` fillers, update, `b` fillers. `b` in {1,2} always, so the update is never next to a dedent.
- Label: +1 if the update runs when the key is present, else -1 = parity of (`not` count, branch). An **octet** = 4 COND x 2 branches with shared names, `d`, `b`, kind. Any one or two factors score 50%.
- `none` rows, 2 per octet, label 0: (a) *after*: update dedented to the loop body after the if/else, preceded by >=1 filler; (b) *other*: COND tests a second parameter `t`, update writes `s`.
- Splits. train: sampled fresh each step, `d` in {1,2,3}, `p` in 1..d. near: 24 octets, same ranges. **far: 48 octets, `d` in {5,6,7}, else-rows with `d-p` >= 3** (both branch-marker distances unseen). kind: 12 octets `+=`, d<=3. fill: 12 octets, new filler, d<=3. Seeds 44101-44105. Hash eval files before training.
- Names are abstracted by `codereader2.prepare`; no name hold-out is claimed.

## 3. Model (`work/branch01/branch_reader.py`, new; imports `<WORK>/review01/xr/codereader2.py` unchanged)
`BranchReader(mode)`: reuse `CodeReader2("identity", True)` members `substrate, local, edge_ctx, norm`; compute `h` exactly as lines "psi ... h = h * valid" of `CodeReader2.heads`; **do not** call span, slot or pointer heads. Pool `h` over each gold span (mean), as `probe.py` `spans()` locates them. Head: `MLP([x, y, x*y]) -> 3 classes` (hidden 128). Auxiliary heads: `x -> 2` (condition true when present), `y -> 3` (then / else / outside). Loss = CE(main) + 0.5 CE(aux x) + 0.5 CE(aux y) + 0.1 geometry penalty as `train2.py`.
Arms differ only in the edge tensor passed to the `h` computation:
- **E** induced `state["world_edge_weight"]`.
- **N** zeros, trained as such (`use_edges=False`, the NT3 `ergt_identity_noedge` construction). Under the identity kernel this is the +-3 window reader, so it replaces the local-window arm.
- **D** order-only control, trained as such: `D[w,i,j] = c` if `j < i` and both valid, else 0 (`in_ctx` then sums the tokens after `i`). `c` = mean nonzero entry of E's edge tensor on the first batch of seed 22301, frozen. Same parameters, no induced geometry.
The Transformer arm is dropped: it does not isolate edges and cannot be afforded.

## 4. Training
From scratch, hidden 64, top-k 16, AdamW 1e-3, **batch 8, 400 steps**, random aliases per step (`c2.collate(ex, rng)`), seeds 22301 and 22302, same row stream for all arms. `torch.set_num_threads(2)`, one fit at a time. Interpreter: `<PYTHON> -B`. No tuning, reruns or extra seeds.

## 5. Gates before the full run (stop and report if any fails)
1. Every eval row prepares, <= 128 tokens, both spans found.
2. Balance on 2,000 train rows and on far: label rate per level of operator, negation, branch, each pair, `d`, `b`, kind within 50 +- 3% (octet rows). Ridge on token counts + length scores <= 60% on near.
3. Locality: in arm N at init, changing one token more than 3 positions from the update leaves its pooled `h` unchanged (< 1e-5). If not, N is not a window reader; say so.
4. Pilot: arm E, seed 22301, 40 steps: finite loss, mean loss of steps 31-40 below steps 1-10, nonzero gradient into `substrate.world_log_scale`. Record s/step and s/row on far; project the total.

## 6. Frozen metrics
Per arm and seed, on near and far: octet-row accuracy (a `none` prediction is wrong), complete octets, `none` recall, **wrong acceptances** (label 0 predicted +-1), false abstentions; near split into *local* (update within 3 tokens of `if`/`else` line) and *nonlocal*; aux-y branch accuracy. For E on far: share of else-rows where any update token has a nonzero edge to or from the `else` token (reachability under top-k 16).

## 7. Decision rules (far octet-row accuracy, 384 rows; both seeds must agree)
- **Valid** only if E scores >= 90% on near. Otherwise **inconclusive: reader undertrained**, no comparison.
- **Edges contribute across distance:** E >= 75% and E - N >= 10 points.
- **Induced geometry specifically:** additionally E - D >= 10. If D >= E - 10: "nonlocal context is needed; induced geometry adds nothing over token order here".
- **Edges contribute only at familiar distance:** E - N >= 10 on near-nonlocal but E < 60% on far.
- **Negative:** E valid and E - N < 10 on far and on near-nonlocal.
- Seeds disagree, or a value falls between thresholds: **inconclusive**, reported as such.
Secondary, never decisive: kind, fill, and the seen 24-case set (loaded as in `probe.py`).

## 8. Budget and drop order
Assumed 0.6 s/step at batch 8 (measured 0.36 at 4, 1.01 at 16), about 260 s per fit with evaluation; 6 fits about 26 min, gates 3 min. Ceiling 40 min compute. If the pilot projects more than 35 min, drop in this order: (1) 24-case, kind, fill evaluations; (2) D seed 22302; (3) 400 -> 300 steps for all arms; (4) far 48 -> 32 octets; (5) arm D entirely (then only the first positive rule can be claimed). Never run E or N with one seed; if that is all that fits, stop and report the gates.
Run order: E-22301, N-22301, E-22302, N-22302, D-22301, D-22302.

## 9. Main risks
- Undertraining in 400 steps; the auxiliary losses and the near gate are the defence.
- Top-k 16 one-hop edges may not reach a distant `else`: a real architectural limit, separated from "did not learn" by the reachability figure.
- D may solve the task; that narrows the claim and is a result.
- Oracle endpoints, one template family, two seeds, no decoy blocks: mechanism evidence only.

Not authorized: corpus training, protected items.
