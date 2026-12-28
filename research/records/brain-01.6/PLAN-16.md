# Brain 01.6 plan (final, written after rehearsals on another seed and before any fresh story exists)

Brief: kit/00-REVIEW.md, kit/01-PILOT.md. Private, offline, one process, two threads, 1,500 s in all (run/LEDGER.jsonl: tests, failed starts, recount and packing included). The store candidate b3551ea is imported read-only from the 01.5 clone. Nothing older is changed or rerun.

## Panel (seed 74300016, one reading per story, reader NT3 21101)
Eight episodes = four twin pairs, two with a one-slot prior, two with a two-slot prior. Twins share slot pair and ordered domains; no family, wording or household is shared with anything. Per episode:
- **Learning:** 1 prior and 4 menu donors as in 01.5. At least one menu question can earn a rule on true links, so clean gains are largely built in.
- **Fresh local bank:** 3 short donors that touch the pair, first in hash order, not screened for informativeness.
- **Peer bank:** 3 of the 5 stories (prior and menu) that the twin already used, by frozen hash, with the twin's own answers. It is experience that another episode paid for. Generator, reader and checker are shared, and menus are screened for teachability, so this is a simulated peer and not another user.
- **Index:** 6 visible stories: 4 open (7 to 9 links, no answer without a rule) and 2 rival (right old answer, changed or opened by at least one rival value).
- **Siblings:** 12 sealed stories: 4 open, 4 exposed, 2 unaffected, 2 unsupported.

Exposed and rival stories hold one or two true shortcut sentences, so that a longer and a shorter proof compete. They are chosen on true relations over all rival completions, before any reading and without regard to what is learned; never redrawn. The cost gaps under rival values are stored. The number that is really right before learning is reported as found.

## Snapshots, all through the real two-source gate
- clean: prior and the donor chosen by trace, true answers.
- **stress (primary):** for every other completion, prior and chosen donor both answer as that completion predicts; the donor is chosen again after the changed prior.
- prior only and donor only: one false answer. Fixed menu: all coherent false pairs for each menu question.
Equal receipts are one snapshot. All attempts stay in the denominators. That coherent false pairs pass the gate is setup, not a finding: the gate treats all completions alike.

## Questions, at most one binary reply per snapshot
Fact option, rule option, route and dispositions as in the brief and `kit/routing.py`. The registered route uses leftover + peer donors (up to 6). Rule probes are also run on 3-donor banks: leftover, fresh local, peer, and a hash sample of 3 from leftover + peer. The rule probe does not look at the index, so its effect on siblings is counted once per snapshot. Indexes are scenarios of the same snapshot; their checks are never added up as if they were paid together.
Other arms: no lesson, no check, fact only, rule only. Mine, secondary: **rule first** (rule probe if there is one, else fact), probe in pure hash order, and probes with an inconsistent reading last.
Replies: right; 5 % wrong, weighted exactly; always wrong. A fact question asks for direct support by a sentence; the true but unstated link is tested as a small fixture.
Index fallback of every arm: the old answer while two answers compete, else the unique surviving answer. Siblings: the state's own answer (accept) is primary; keep, defer, X and G are shown beside it as free controls.

**Retrospective indexes.** Misread links are rare in short stories, so the fact option may stay untested. For every episode 90 spent 01.5 readings, picked by hash, serve as extra indexes for the clean and stress snapshots. They cost no reading, their references were opened before, and they are always reported apart.

## What is decided before the run
- A fact check changes only its index. On siblings, fact only equals no check.
- After a truthful NO on a wrong bundle the state equals "no lesson". The benefit on siblings is therefore coverage of the probe times the damage of the bundle, and exposed siblings were chosen so that damage is possible.
- A truthful probe of a wrong bundle says NO nearly always when one is eligible. Coverage and STOP are the real measure of a bank. False disputes on right bundles measure reading errors.
- A new gate pass admits a quarantined rule again, since its receipts are untouched. A NO kept as an eliminating receipt leaves no completion, so nothing is admitted. Both are asserted, not discovered.

## Registered comparisons. Unit: the twin pair (n = 4)
Snapshots are averaged within an episode, episodes within a pair. No p-values: with four pairs the smallest two-sided sign test gives 0.125.
- **C1, primary.** Route against no check, siblings right minus wrong, stress. Supported if at least 3 pairs gain and none loses, and on clean snapshots no right sibling is lost with truthful replies. The 5 % arm is reported beside it.
- **C2.** Probe coverage on wrong bundles: peer against fresh local (expected equal) and fresh local against leftover (depletion). Same 3-of-4 rule. No claim from the bank of 6 against banks of 3.
- **C3.** Route against rule first, index plus siblings, only where an alert exists and both options are available. Fresh cases decide; retrospective ones are shown apart. Fewer than 3 pairs: untested.
Everything else is descriptive: route against rule only and fact only, trace against forecast and R, positive-forecast and uniform choice.

## Store
Real files, new processes and a failing teacher on every clean snapshot and on one wrong snapshot per episode (first in hash order): gate, siblings, quarantine on a copy, siblings, gate again, restored state, root withdrawal, late copies, clean rebuild, a second scope with another value.

## Order and resume
make16, read16, plan16, study16 lock, run16, study16 score. `bash all16.sh`; finished steps refuse to run twice.

## Expectations
C1 supported. C2: peer about equal to fresh, both above leftover. C3 likely untested on fresh stories; on old ones the fact check repairs the index while a wrong bundle keeps harming siblings, so rule first should win when the bundle is wrong and route when it is right.
