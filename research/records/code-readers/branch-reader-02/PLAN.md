# Branch Reader 02 | preregistered plan for the next session (plan only)

**Question.** With position and signature shortcuts removed and the branch requiring *scope*, does the natively trained ERGT encoder read operator x negation x branch at unseen distances and in unseen structures, and do induced edges beat (a) no edges and (b) order-only context?
Parent: Branch Reader 01, verifier findings 1-6. Its verdict "edges contribute" is *provisional*: "an `else` precedes the update" plus absolute position solved that task.

## 1. Generator (`work/branch02/gen_branch2.py`, copied from `work/branch01/gen_branch.py`)
1. **Uniform signature:** every row is `def f(xs, s, t, c):`.
2. **Position randomised in data, not in the model.** The substrate is locked; removing its sinusoid changes ERGT itself (later ablation). Insert `u` fillers before the `for` and `v` between `k = ...` and the target `if`: train `u+v` in 0..6, test 0..2. Gate: absolute token index of condition and update, and row length, of every test row lie inside the training range. Relative distance is then the only unseen quantity for every arm; N can no longer fail by position extrapolation.
3. **Scope, not presence.** Decoy `if/else` blocks use the same four COND forms on `t`, so they match the target after abstraction. Structures: S0 plain; S1 decoy before the target `if`; S2 decoy after it; S3 update inside an inner `if c > 0:`/`else:` nested in the target's then- or else-body (the nearest `else` is uninformative); S4 decoy nested in the body without the update.
4. **`none` rows (label 0), 2 per octet:** *after* (update after the target block, >= 1 filler); *other* (update inside a decoy governed by `t`; the gold condition span is still the target).
5. **Splits** (seeds 44201-44204). train: S0-S3, `d` in 1..3. near, 16 octets: same; validity only, declared in-distribution. **far, 32 octets:** S0-S3, `d` in 5..6, marker distance >= 3 fillers. **novel, 32 octets:** unseen compositions S1+S3, S2+S3, S4, S4+S1, `d` in 1..3. Rows over 128 tokens are resampled.

## 2. Arms and seeds (model, head and losses as 01)
E induced edges, N zeros, D order-only. From scratch, batch 8, **350 steps**, seeds 22401 / 22402. Four fits are affordable (about 500 s each at the measured 1 s/step, evaluation included).
- **D-01 far within 10 points of E-01:** run E x2 and D x2. N is covered by gate G3.
- **D-01 far more than 10 points below E-01:** run E x2 and N x2, then D-22401 only if >= 10 minutes remain.
Order: E-s1, control-s1, E-s2, control-s2.

## 3. Cheap checks first (forward only, saved 01 E models, about 4 minutes)
- **C1 reachability.** On far-02 and novel-02: share of rows where an update token has a nonzero top-16 edge to or from its governing `if`/`else` token. Also 01 far accuracy by reachability.
- **C2 knockout.** On 01 far rows: zero only the edges between update tokens and the governing marker; separately zero all edges of update tokens. Record the drops.
- **Stop rule:** reachability below 20% on both panels in both seeds *and* targeted knockout drop under 10 points. Then one-hop top-16 edges cannot carry scope: do not run the grid, record the limit, and plan the mechanism question (top-k, two hops) separately.

## 4. Gates before the grid
- G1 every row prepares, <= 128 tokens, spans found, labels equal an independent `ast` evaluation.
- G2 on every panel each of {else-before-update, `else` count, `if` count, absolute update index, length, `u`, `v`, structure, any pair of octet factors} predicts the label within 50 +- 5%; ridge on token counts and positions <= 60%.
- G3 a one-token edit outside the +-3 window leaves N's pooled state unchanged.
- G4 abstracted structures (fillers collapsed) seen in 2,000 training rows: under 10% of near, none of far or novel.
- G5 pilot E, 40 steps: loss falls; project the time. **If E-s1 near < 90%, stop** and report "undertrained"; run no controls.

## 5. Metrics and rules (octet-row accuracy; far and novel judged separately; both seeds must agree)
Also report complete octets, wrong acceptances, abstentions, branch-head accuracy, accuracy by reachability.
- Valid: E near >= 90%.
- **Scope read:** E >= 75% on the panel.
- **D branch, induced geometry contributes:** E - D >= 10. If D >= E - 10: "order-only context suffices; induced geometry adds nothing for control scope here".
- **N branch, edges contribute:** E - N >= 10, an effect under position control. "Induced" is claimed only if D-s1 is also >= 10 below E-s1.
- Negative: E valid but < 60% on far and novel.
- Otherwise inconclusive.

## 6. When to give up on ERGT edges for control scope in code
Any one of: the C1/C2 stop rule fires; E is valid but negative in both seeds; D is within 10 points of E on both panels in both seeds. Then no more reruns of this reader for control scope; reopen only with a changed mechanism and new evidence.

## 7. Budget and drop order
Checks 4 min, gates and pilot 4 min, four fits about 34 min; ceiling 40. Drop: (1) far and novel to 24 octets; (2) 300 steps for all arms; (3) control seed 2, reported as one seed, provisional. Never run E with one seed.

## 8. Risks
Undertraining on the harder task; longer rows exceed 1 s/step; oracle endpoints, one template family, two seeds: mechanism evidence only.
