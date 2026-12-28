# Brain 01.5 plan (final, written after rehearsals on spent data and before any fresh story exists)

Brief: kit/00-REVIEW.md, kit/01-PILOT.md. Private, offline, one process, two threads, 25 minutes in all (run/LEDGER.jsonl, tests and failed starts included). Results of 01.4 stay frozen.

## A. Store repair (isolated clone `store/` of the private app, branch brain015/evidence-roots, no merge, no push)
An old file opens and projects unchanged. Its first binding makes it schema v2, which older code refuses, because older code would ignore revocations.
- Every bound record names complete support sets of canonical roots. The root of a receipt comes from a local register (story -> family), never from the record. A derivative names its upstream records in the same scope and inherits their roots. A lesson has one set per minimal group of receipts for which the gate, run on that group alone, admits the rule.
- `revoke_root(owner, scope, root)` is permanent and valid before any arrival. `withdraw` on a receipt revokes its root; `remove_alias` deletes a name only.
- Two live records of one root with different evidence: disputed, inactive. Unknown origin: quarantined. A record that names sources waits and settles when they arrive. A binding never changes.
- A record is live while one set is wholly live and has the quorum. A learned rule carries the digest of the live origins it was computed from; if they moved, the target process does not serve it until the gate has run again.
- Limits: a dishonest register or a source that claims a new family is not detected. Revocation is per scope by design.
Done before this freeze: the recorded failure reproduced with the old code on 12 branches, the same files replayed on the new code, 16 root tests (all 5,040 orders of seven events), the app's store tests.

## B1. Unassisted transfer (primary)
New seed 74300015, builder of 01.4: 8 scheduled episodes, 1 prior + 4 menu donors, 8 targets + 2 + 2 controls; every earlier wording excluded, 01.4 included; a repeated household stops the build. Episodes are still chosen for feasibility on true relations (at least one question can earn a rule), so with right reading gains are largely built in; STOPs and unteachable menus are counted. One reading per story, reader seed 21101. Selectors trace and forecast, plus separation averaged over ties, uniform, none; two-source gate; plain table; rules removed on a copy; restart; a second scope with the same origins and a rule of another value for the same slot, so that a leak would change answers. One extra branch per episode holds all five receipts, to see rules with more than one basis survive or fall. Plans lock before replies, states lock before targets.
For every target three decision rules are recorded before the reference opens: keep the old answer, accept the new one, defer on a clash. Both hypotheses of a changed answer are stored as a disputed note that rests on the rule. No path, tie, clash and unsupported stay separate.
Verdict: transfer needs gains that vanish without the rule and no teacher attempt. The stronger result needs no new wrong answer and no scope leak. Gate U only as a sandbox row.

## B2. Clash diagnosis (sandbox; runs after B1 is scored; writes nothing back)
A clash is two different unique answers before and after a rule. At most one binary fact check per clash, never about the question pair. A link and its exact inverse are one claim; a pair the reader read inconsistently stays two claims. A NO removes the claim and its exact inverse; then the kit's `decide_after_check`. A YES never decides.
Pool: difference = (old must - new may) + (new must - old may).
Policies: keep, accept, defer; one arbitrary emitted claim; difference; alert first; alert only (else no check); **look-ahead** (mine, exploratory): claims of the pool whose NO would decide, alert first, else no check.
Equally ranked claims are averaged exactly; the kit's hash choice is recorded too. Checker: right; 5 % wrong, computed exactly per claim, so errors are the same for all policies; always wrong.
Fair comparison: at full coverage, where every deferred case falls back to keep (or accept), and per check. Intervals resample whole stories.
**Registered main question:** on natural readings, does "alert first, else keep" end with more right minus wrong than "keep" with a right checker and with 5 % errors? Seen before on spent data: 19 clashes of 01.3, 12.5 against 8 right; ChatGPT's archive study.
1. **Natural readings, restored rule:** 600 fresh stories of 8 relations, one reading each, no selection after drawing; each rule class that a winning proof needs is removed and restored. Correct rules only, natural reading errors, not learned admissions. A statement needs at least 5 distinct stories each with a helpful and a harmful switch.
2. **Constructed challenge:** true graphs with planted faults, up to 4 cases per category and fault type (wrong rule, wrong link, both), at most one case per family and fault type; 76 % of planted links wrong in one direction only, as in the 01.3 readings. Categories 4 to 6 (answer becomes open, open becomes wrong, right beside an irrelevant fault) have no two rivals; they are scored for keep, accept and defer only. Cells that cannot exist are reported empty. The sets are never pooled.
Not possible here: a rule-support arm, since every rule in both sets counts as supported. Fact checks cannot expose a wrong rule on a right graph; that is reported by fault type.

Order: A, B1 (make, read, plan, run, score), B2 (natural make and read, challenge make, lock, score). Resume: `bash all15.sh STEP`. Rehearsal used only spent 01.3 and 01.4 data.

## Expectations
Store: passes. Transfer: positive again, trace = forecast again. Clashes: accept and keep about even; alert first beats both at full coverage with a right checker and mostly keeps this at 5 %; look-ahead adds little; a wrong reply is dangerous for every policy, since a NO acts at once; no policy detects a wrong rule on a right graph.
