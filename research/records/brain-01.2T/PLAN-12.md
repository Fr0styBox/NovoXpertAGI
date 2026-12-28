# Brain 01.2T: run plan, written before any story of the new panel exists

Status: no 01.2 run existed, so arm T joins the parent plan before the freeze (kit, "No frozen 01.2 run yet").
Parent rules: `kit/previous/01-RUN.md`. Trace rules: `kit/01-TRACE-PROTOCOL.md`. Where they are explicit they apply unchanged.

## 1. Seen before this plan (retrospective, 900 finished stories of 01.1, no model run, `cached.py`)
- Trace equals the solver on 900 of 900 (answer, status, cost).
- The text cue marks 140 of the 164 errors that the inverse check cannot see, and nothing else among 16,132 unflagged directions.
- Tier 1 or 2: 47 claims. With a perfect checker 35 answers gained, 2 lost, 10 unchanged. 41 of the 47 already carry an H alert, so T mostly changes the order of H, not its set.
- 54 wrong or open answers. One check on an emitted claim repairs 38. In 6 a stated pair was not emitted in any direction.
These numbers shaped sections 4 and 5. They confirm nothing.

## 2. Panel
400 new stories, 200 with k = 4 and 200 with k = 8, kind `distractors`, same generator and pool as 01.1, seed 74100001, own families.
Wordings disjoint from every earlier set. Stream order, nothing dropped. Reader, seed 21101, solver and 16 type rules as in 01.1. Template overlap with earlier panels exists and is reported.
History for L: the 300 F donors of 01.1 (never scored, both lengths), read once more for their emissions. Not the 900.

## 3. Arms, one base read per story
C no check. A0 = G output unchecked, A = G output then alerts, margin. B alerts, margin. M margin. Random. H alert or text cue, margin. L history rate, margin. T trace tier, then H.
Budgets per 200 stories: 0, 25, 50 (primary). Also 10, as a secondary point. One pool per stratum. Canonical claims, one charge each.
Checker: yes if the claim is a stated relation or its exact inverse. NO removes the claim and its exact inverse. YES keeps it, adds its inverse, and replaces other labels in these two slots. Replies of one budget are applied together to the arm's own snapshot.

## 4. Two added arms (ours), same budget, same checker, no extra model read
- **S, sequential trace.** After every reply the story is rebuilt from the direct edges, traced again and its tiers are recomputed. Next question: top of (-current tier, -H alert, margin, tie) over all unasked claims of the stratum. Only the tier is recomputed; alerts, cues and margins stay as in the base read. A claim is never asked twice. Reason: a true correction can uncover the next error; T fixes its list before the first reply.
- **P, S plus proposals.** Only for a story whose current state gives no answer: the reader's strongest non-emitted relation for a pair with no emission in either direction, or for a pair whose claim was refuted, if YES would give an answer. The pair of the question itself is never proposed, and the checker confirms stated links only, never derived ones. One open proposal per story, at most 3 per story and 10 per stratum. Rank: after tier 1, before tier 0, smallest distance to emission first. The question is again yes/no. Reason: a selector limited to emissions can never repair a relation that was not read.

## 5. Comparisons
- Primary for the trace: T against H at Q = 50, correct answers, both lengths pooled; paired, exact sign test, descriptive because the panel is small. Expected from section 1: about 21 tier claims in 400 stories, all asked by T within Q = 25, only part of them by H.
- Primary for the parent: ordered pairs with a wrong final label at Q = 50.
- Secondary: B-M, A-B, A-A0, H-B, H-M, L-H, L-M, S-T, P-S. Answers and pairs at every budget, by length.
- Harm: no promotion with a new wrong answer, a lost correct answer or a lost true link not explained by a checked fact, in either length.
- Falsifiers. Trace: T has no more correct answers than H at Q = 50 while at least 6 stories differ, or T loses more answers than it gains against C. Fewer than 6 stories with a different answer state: unresolved. 6 to 0 is the smallest result with p below 0.05.
- Guard: T-H is also counted in wrong pairs. More answers with more wrong pairs reads "answer gain at graph cost, no promotion".
- S and P fail only with at least 5 exposed stories and no net gain over T and S; with fewer they are unresolved. Section 1 suggests about 4 and 3 exposed stories, so unresolved is likely.
- Honest reading of a T win: better order under a scarce budget, not new detection. A tier 1 YES licenses the inverse of a true relation; it does not find an error. Every changed answer is therefore reported by tier and reply.

## 6. Blindness and checks
Rankings see opaque ids, margins, alerts, cues and tiers. T, S and P sidecars see the question, genders and predicted graph. Labels are in a separate file and are opened by the checker only; all fixed lists (A to T) are saved and hashed first. S and P get one reply at a time by design; their selection function receives replies only, and must repeat the same walk from the recorded replies.
Check: scrambled labels leave every fixed list unchanged. Every trace must equal the solver; a mismatch is kept and reported.
Reader evidence: for each emitted claim of each story, anchor, slot, mention shares and score reconstruction from the same states, by a read-only copy of the reader's forward; logits must be bit-equal.
For every gained or lost answer: replay with only that check, and replay of the final graph without that check. No new selection is made in these replays.

## 7. Cost
20 minutes of numerical time in total with preparation, rehearsal (development stories only), history and retries. One process, two threads. No training, install, network or push. Off by default: nothing in the engine or application changes.

## 8. Deviations from the kit, and review
- P uses non-emitted reader scores. The kit limits the matched family to emissions, so P is exploratory and outside it. A to T and S never see these scores.
- S and P are our additions. Their choices depend on earlier replies, so they have no list to freeze.
- A planner agent criticised this plan before the freeze; its points are built in above. T's charges for claims already settled by an earlier YES are counted and reported.
