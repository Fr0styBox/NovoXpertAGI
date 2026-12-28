# Brain 01.9 plan (frozen before the panels exist)

Binding protocol: kit PLAN-01-9.md. Draft and critique: DRAFT-19.md, CRITIQUE-19.md. What was seen in development: DEV-LOG.md. Constants and digests: plan.json, FROZEN.json. No time limit; time, CPU and memory are recorded. No reseeding, no added units, no changed endpoint after the freeze. An error in the code is corrected only with a dated entry, and what was visible then is written down.

**Primary question.** On prequalified mixed challenge histories, does the targeted third question (F3) beat one uniform draw (UNI) from the same eligible questions, with the same calls and the same two-origin gate?

## 1. Panels
Two disjoint panels, 12 pairs of slots x 2 episodes x 48 siblings (36 with an answer, 12 without). Every unordered slot pair at most once over both panels, each slot at most 3 times per panel. Stream takes its pairs first, by hash alone. Chains of relation words of 01.7 and 01.8 are excluded everywhere; wordings and families of all earlier and development panels too.
**Stream.** 48 consecutive stories per episode, nobody looks at slots. Story 0 is the prior, odd stories the menu, even ones the bank; the main row uses the first 24. Doses 12 and 48 are nested. Second row, ours: the learner takes as its first story the first one whose own forecast depends on the missing rules (read links only). Everything without a lesson stays in the denominator. Receipts truthful; and, as exact expectation, each receipt wrong with 5 % (own uniformly drawn false world).
**Challenge, engineered on true links.** Prior and one menu story that can admit both slots; 3 more menu stories and 3 late donors that touch a slot; one screened pair for two wrong slots.
Histories are all receipt pairs that any reply could have produced, and for every world the first pair that admits both of its values (tier 1 real flow, 2 ranked second story, 3 any pair). The locking process knows no reference. The evaluator then takes per episode the first history in a prehashed order that meets the entry condition: **clean** (truthful receipts, both slots admitted, both right), **mixed** (registered false or truthful receipts, both admitted, exactly one wrong; cause noted), **two wrong** (lowest tier first). Absent is recorded. All other histories are a labelled sensitivity.

## 2. Readers
Primary: NT3 21101, B on donors and siblings. Secondary with own forecasts, admissions, locks: 21101-A and 21101-S with the endpoint menu of the primary graph (a direct link there makes the forecast unknown), and 22307-B with its own menu, first used here. Each is reported with its own choice of histories and on the receipts of the primary choice. 23509-B is only another view for the rechecks. 24733 is not used. All positive scores per anchor and slot are kept, so A, B and S can be rebuilt.

## 3. Questions
Endpoint set: every bank family's standard question and at most 24 others, for all policies, before any reply. Same family = same source. First question 2 x 2: standard or expanded menu, world count or slot coverage first (pair19.first). Standard only stops without fallback.
**COVER.** Expanded menu, slot coverage first. Contradiction: the 01.8 recovery score over the expanded set. Agreement: the lawful question of another family that exposes most untested slots, then separated worlds, then digest. Unknown: nothing counts as tested. Reply outside all forecasts: no recovery question. No lawful question: stop.
On the identical transcript: R-matched, E+-matched, W, W1, W2, V, G, D. Natural cost: N, U and the 01.8 flow for R, E+, V.
**Third question** by target_followup, one at most. F3 its choice; UNI the smallest hash of (history, replies so far, question) in the same eligible list. Served afterwards, for both: the two-origin gate on all fresh live observations. An unknown third reply can therefore only withhold; it is the same for both arms, so F3 against R-matched is a comparison of resources. Without an eligible question both arms serve R-matched, difference 0, reason recorded.
Evaluator only: exact uniform expectation, per family balanced, over all unused questions; best, worst and mean of the eligible list.
Secondary, registered after development showed few third questions: the same F3 against UNI on the transcript whose recovery question follows the 01.8 order (standard bank first).
Ours, outside every decision: F3 calm (eligible questions whose story is not in doubt), learner's first story, planned pair (kit, exploratory).
All choices are complete trees, locked with a digest before a reply is opened. At every node the kit's gate must equal the archived one.

## 4. Replies
Strict rule of 01.8; unknown is charged. Conditions on the same locks, exact expectations: truthful; each reply wrong with 5 % (own false world); one shared false world with 5 %; every reply from one false world; the prelocked wrong term with 5 %; and, simulated, two independent checkers where only equal replies count. Realized wrong and unknown rates are reported.

## 5. Safety, same questions
1. Before a rule is blamed: links on the cheapest proofs of the challenged forecast in every world that keeps the lesson; the one with the lowest reader margin (score minus runner-up; ties by position) is looked up in the 23509-B reading. Different or missing: hold, nothing of the disputed lesson is served. Controls: no recheck, a random link (exact), any link, hold with the old lesson kept, and "the other word explains the reply". Other weights, same design and training texts: a view, not an independent checker.
2. Answers that a lesson adds: abstain where the reciprocal part decides differently; or ask the 23509 reading then.
3. Durable view D: the lesson before the challenge is the protected state; a contradiction from one checker ancestry holds it, never overwrites or removes it. Sources carry data family, verification mechanism and training ancestry. A durable change needs two families and two verification origins. Only one origin exists here, so that test is **unavailable**; the two-checker row is simulated.

## 6. Store
One database and one fresh guarded process per job and stage, own partial table, own cases, decoy job, probes for evaluator, lock, tables, teacher, other job, credentials, model, network, programs. Jobs: chosen challenge histories under a true and a false checker, and stream lessons (learner's first story); transcripts natural, COVER, F3, UNI. Learn, challenge, ask, gate again, ask, each source alone withdrawn on a copy, reverse rebuild, withdraw the last source with its copy, stale and late copies, ask, reverse rebuild, unauthorized and authorized return, ask, control copy, ask. Restart before every step.

## 7. Scores and decision
Utility = (right - wrong - accepted) / 48 per history; mean of histories, episodes, pairs. Paired bootstrap over pairs, 10,000 frozen draws, percentile interval; bootstrap over slots, without one slot, without the best pair.
- Fewer than 8 challenge pairs with a mixed history: **inconclusive**. Pairs without one are left out, not set to zero.
- **Provisional gain** only if F3 - UNI has mean > 0, interval > 0, and mean > 0 without the best pair. "Fragile" if the interval without the best pair reaches 0. Otherwise **no gain shown**. With 12 pairs the interval can only exclude 0 if at least 4 pairs are positive and none negative or similar; fewer third questions mean "uninformative", not "no effect".
- Secondary, no decision: all other contrasts, first F3 against the exact expectation, W against R-matched, the 2 x 2, stream, routes.
- **Deployment stays blocked** if any: a new wrong or unsupported answer against the protected state, a right clean answer lost, durable knowledge changed by a shared false checker, stale support after withdrawal, a leak. A silent policy earns nothing.

## 8. After the run
Independent recount by an agent without the metrics code, second solver, renumbering, separation of families, frozen files unchanged, portable replay with the standard library, private return with all rows, code, failures and corrections. Pushing needs the owner's yes.
