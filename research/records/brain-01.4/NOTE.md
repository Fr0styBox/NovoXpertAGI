# Brain 01.4 with supplement 01.4R: result

Pilot, one run, frozen before the panel existed. Eight episodes, 136 new synthetic stories, none dropped. Reader: NT3 `ergt_identity` seed 21101, frozen. Internal tests, not independent evidence.

**In one line:** one well-chosen question about one story gave rules that solved 41 new questions about other families after a restart, with the teacher disconnected, and broke one answer that had been right.

## Verdicts

| Claim | Verdict |
|---|---|
| 1. Transfer | **Shown on this panel.** Net gain 40 with the trace selector; knowing all hidden rules would give 58. Taking the rules away on a copy of the store removes every gain, restoring them brings it back. No teacher call. The stronger signal is **not** met: gains on two rules in each two-slot episode, but one new wrong answer. |
| 2. Better question choice | **Larger gain, but the full criterion is not met.** Trace 40, separation 16, random choice 14, no question 0. The criterion also forbids extra wrong answers, and trace made one more than separation. The lead over separation is also partly luck, see below. |
| 2b. Value of tracing itself | **Unresolved.** Trace, admission and forecast chose the same question in all eight episodes. |
| 2c. Value of R (01.4R) | **Unresolved.** R chose differently from trace in one episode, with the same result. It fell back to trace in two. |
| 3. Safe correction | **Not passed.** The planned checks held: restart, withdrawal, replay, repeated family, scope and an unrelated rule in 52 of 52 branches, and no corrupted reply produced a wrong stored rule. An extra test after the result found a gap: a receipt copied under another record name keeps the rule alive after the original is withdrawn, in 12 of 12 branches. |
| 4. Autonomy | The candidate slots and values were supplied. The program chose the question, checked the evidence, admitted the rule, stored it and solved. A plain table with the same gate accepts the same rules in 32 of 32 branches, so the store adds provenance and rollback, not better learning. |

## Three corrections from the recount

**Ties flatter the lead over separation.** In all four two-slot episodes the separation score was exactly tied at the top, and the fixed hash tie-break decided. It got 16. Averaged over all ways to break the ties it gets 23.2 (range 12 to 34). The expected lead of trace is therefore about 17, not 24, and 6 in the worst case. The lead of 26 over random choice does not depend on ties.

**The withdrawal gap.** The gate refuses a second record of the same family while the first is live. Once the first is withdrawn, the copy counts. Withdrawing by family instead of by record removes the rule in all 12 branches. Tested on copies; the store code is unchanged.

**Checks that could hardly fail.** Nothing was ever stored in the other scope. The answer cache equals the baseline, since no target was asked before. The solver never touches the teacher stub. Only 13 of the 52 branches held a learned rule to undo. Every supported target was chosen so that one hidden rule opens it on true links, so with right reading a right rule must produce gains. "No wrong rule under true replies" is largely built in as well.

## Net gain by stratum (40 target and control stories with an answer per stratum)

| Stratum | none | trace = admission = forecast = R = H | separation | random | best single question | all rules known |
|---|---:|---:|---:|---:|---:|---:|
| One-slot prior (e0-e3) | 0 | 10 | 4 | 3.5 | 10 | 28 |
| Two-slot prior (e4-e7) | 0 | 30 | 12 | 10.5 | 30 | 30 |

Read the two rows differently. In the one-slot episodes the panel usually holds a single question that can earn a rule, and it only **confirms** a value the prior had already fixed; the lead over separation there says that the selector finds this question, nothing more. In the two-slot episodes two questions can each earn a rule, the values were still open, and the selector found the one that **newly settled both** each time. That is the stronger half: 31 of the 41 gains.

Episode e3 is a clean miss: one question could have earned a rule with perfect reading, but the reader had invented three links in that story, and all main selectors stopped.

## Cold start (diagnostic, simulated, no lasting authority)

One question without a prior, rule used from a single source: trace 22, separation 23, random 8.25. With one corrupted reply all ten rules that this preview accepted were wrong (trace: five new wrong answers and one false answer to an unsupported question). The same kind of error produced no wrong rule under the two-source gate. This is the clearest argument for the second source. One corrupted reply still confirmed a right rule, which gives separation and R a gain of 4 in that condition. The limit: 12 of 32 questions had no other plausible label to corrupt, and one false reply can hardly pass a two-source gate by design.

## The one wrong answer: a right rule can do harm

The rule was correct. The story was an unaffected control, answered correctly before. The reader had added two links that are not in the family. One of them combined with the new rule into a proof one step shorter than the true one, and the shorter one won. Without that link the answer stays right; the other false link has no effect. On the true links the answer stays right with the rule. So a correct lesson can activate a dormant misread link.

Exploratory, tried after seeing the result: if a new rule may open a question but may not replace an existing answer, the damage disappears and nothing is lost (41 gains, no new wrong answer). One case only; it must be tested on a new panel, including cases where the replacement would be right.

## What remains open

Under the best question of each episode 58 of 80 answerable stories end right, 18 wait for a rule that one question did not earn, and 4 fail through reading even with all rules known.

37 of 41 gains need only the rule key that the donor proofs used; 4 need its inverse partner, which the study treats as the same rule.

## 01.4R diagnostics

300 donor and completion pairs: 224 answered, 63 without a path, 13 ties. Costs of all labels agree between two algorithms. In 40 a losing label survives. 30 winners have several proof masks, but in none was a slot pair spread over proofs without one proof using both. So the loss described in the supplement (the union hides an either/or) did not occur with two slots here. The archive analysis in the supplement stands on its own; this panel neither confirms nor refutes it. Both slots were needed together in 43 pairs.

In e7 the field `prior_alive_on_true_links` says 4; the finished story gives 3, the same as under real reading. The value was taken before the extra sentences were added. Nothing else uses it, and the record stays as stored.

## My own additions (registered before labels, secondary)

- **H** values a rule by how many of 100 old unlabelled stories it opens. Same choice as trace in every episode with room for gain: unresolved.
- **Gate U** lets "no path" count against a candidate value. Over all 32 questions it earned a rule in 17 instead of 12 and raised the random-choice gain from 14 to 20, with no additional wrong answer and one additional conflict. The best single question gains the same 40. Simulated only. It trusts the reading more and deserves a harder test.

## Deviations

- The panel was redesigned three times during rehearsals on another seed, before the freeze. Without the final feasibility step only 3 of 8 episodes could earn any rule on true links. That scarcity is a finding: in a sparse rule table most single questions teach nothing.
- Feasibility used true relations and the admission gate, never a selector's score. This favours selectors that look at the gate over separation, which does not know it.
- Wrong candidate values were chosen among types that still compose, not at random.
- Each story was read once with one identical replay. No reading was shared with an older panel.
- Ignoring gender, 13 of 96 targets repeat the type sequence of some donor, 2 of them within their own episode. No word sequence is shared.
- The same targets served the warm and the cold condition.
- Labels, types and slots are aliases; the map stays local.

## Cost

11.5 of 25 minutes in all, rehearsals, failed starts and the tests after the result included. The run itself took 4.2 minutes. One process, two threads, no network, no training. The recount is not included.

**Recount.** A second agent with its own solver, back-tracing, gate and rankers made about 15,700 checks: labels, 300 forecasts, states, choices, all 9,648 rows and all totals. One mismatch, the e7 field above. Not recounted: the choices of H and HU, the risk inputs, the exploratory key and rival counts, and the reader. Internal, not independent evidence.

## Proposal for the next step

First close the withdrawal gap: withdraw by family. Then one panel with three frozen questions: (1) does "open but never overwrite, report instead" keep the gains and prevent the harm; (2) gate U against the two-source gate with misread links and corrupted replies placed so that both can fail; (3) episodes in which trace, forecast and R must disagree, since this panel cannot tell them apart. Ties should be averaged, not broken by a hash.
