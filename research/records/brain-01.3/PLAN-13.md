# Brain 01.3 plan (written before any new story exists)

Brief: kit/00-REPLY-TO-CLAUDE.md, kit/01-PILOT.md. Private, simulation only, nothing on by default. One process, two threads, 25 minutes in all, ledger in run/LEDGER.jsonl.

## Panel
Seed 74200001, 200 stories with 4 and 200 with 8 relations, generator and reader (NT3 identity seed 21101) as in 01.2T. Excluded: every masked wording used before, 01.2T included. Q1 is the generator's long question. Q2, Q3: hidden, drawn by the evaluator before any reading. Candidates are ordered pairs of people that are not Q1 or its reverse, not directly stated in either direction, at path length 2 or more, with one answer from the reference solver on the true graph without filling. Order: sha256 of (seed, story id, pair). Q2 is the first; Q3 is the first on another unordered pair with a different path length, else the first on another pair. A story without two such pairs is replaced and counted; this selects on the true graph, before any reading. Lengths and proof overlap with Q1 go only to the scoring file.

Three files: items.json (text, genders, Q1), sealed/checker.json (true relations, opened by the checker only), sealed/future.json (answers, Q2, Q3, opened only after the locks).

## Common answering view
Solve the graph. Without an answer, add for every emitted link the missing reverse link if that ordered slot is empty, the inverse word is exact in both directions and the link was not refuted, then solve once more. Added links leave no trace. Same rule for Q0, every arm, both hypothetical replies and Q2, Q3. Difference from 01.2T: its fixed lists used no fill; the later exploratory fill had no veto (without effect there, the veto forbids refuted links, although their reverse can only come from the links that a NO already removed). After a NO the emptied slot may be filled from a conflicting opposite link; the number of priority claims that rest on a filled hypothetical branch is logged. Q0, H and T are also scored with the fill ablated at answering only: same lists, same replies.

## Arms (pool: emitted canonical claims; ties by a fixed digest)
- H: graph or text alert first, then reader margin.
- W: claims in any minimum proof of the current answer or tied answers first, then H order. No proof: H order.
- T: tier 2 (in the proof, and NO changes one answer to another), tier 1 (no answer now, YES or NO gives one), then H. Both branches use the answering view.
- Mix: slots T,T,T,H,H, unused T slots go to H (kit `choose`).
- T2: the list of T. If the first reply changes the Q1 answer or its status, a second checker is paid (kit `verify`). Disagreement or budget end: no change. If the first check is number 10, Q10 keeps the state before it and the second is charged as number 11.
- S: T with re-tracing after every reply. P: S plus reader candidates that were not emitted, as in 01.2T (at most 10 per stratum, 3 per story, never the Q1 pair).
- D (my addition, secondary): the list of T. A reply is surprising if the claim is still more likely the opposite of the reply, given the share of false claims in the disclosed 01.1 donor history with the same alerts and the same priority (run/prior.json, half a count added on each side) and an assumed checker error of 5 %. Only a surprising reply buys a second check; same pending, prefix and cap rules as T2; disagreement: no change. The assumption stays 5 % at every real rate, so at 5 % it is exactly right, which favours D there. Surprising in practice: a NO on an unalerted claim and a YES on a claim whose wording has no support. The priority cells of the history are small (15 unalerted priority claims, none false).

## Budgets, noise
Q 0, 10, 25 per stratum of 200; Q10 is a prefix of Q25. Error 0 (one run), 5 % and 10 % (replicas 0-9), kit `simulated_reply`, key: story id and canonical claim id. A second check costs one. Correlated control at 5 %: T2 and D with the same error in both checkers, once known to the controller, once hidden from it.

## Order of work
make, freeze, read once, lists, act (opens checker.json only; writes every reply, every state and one digest), then score (checks the digest, opens future.json). Arms run in the brief's order: H, W, T, Mix, T2 at 0, 5, 10 %; then D; then S, P; then the correlated control. Q2 and Q3 are answered from the locked state, separately, with no checks. Graph errors are counted before any filling.

## Reported
As the brief lists. Replicas are averaged within a story first; spread over the ten replicas is given; no p-values over replicas. Selected-set differences are reported next to every contrast; none means inconclusive.
Floors, per stratum, never pooled: a contrast with fewer than 3 different checks on average, or with fewer than 5 stories whose value differs in any replica, is called inconclusive, not equal. T2 and D also need 5 wrong first replies on priority claims over the ten replicas. Also logged: overlap of the second checks of T2 and D, T - W split by the state of Q1 at Q0 (W cannot reach a story without a proof), P proposals that fall on a hidden pair, priority claims that needed the fill.

## Fixed readings
1. Primary: T - H on Q1 correct, Q25, 5 %; then T - W. T > H and T <= W: value of the YES/NO probe unresolved.
2. Mix - T: supported only if mean future correct rises while Q1 correct does not fall, wrong answers do not rise and wrong ordered pairs do not rise. Otherwise the trade-off is named.
3. T2 - T and D - T: wrong answers down, against coverage, abstentions and Q1 correct at the same cost.
4. S - T, P - S: secondary, candidate exposure stated. No arm is promoted.

My expectations: T > H on Q1 at every noise level, smaller than in 01.2T because of the fill; T about equal to W on eight relations at Q10 but better on Q25; Mix loses little and gains little on the future; at 10 % error a false NO on a decisive claim is the main harm, and D removes more of it per check than T2 while T2 protects Q1 answers in particular.

Plan critique by a second model before the freeze (Fable, plan and code reading only): D's prior made conditional on priority, floors added, the checker removed from the planner module, trace failures counted, order of arms fixed. Its guess that unalerted priority claims are false far more often than 8 % is not supported by the donor history (0 of 15), which is too small to exclude it.
