# Brain 01.7 plan (frozen before the panel exists)

Follows 00-START-HERE, 01-PILOT and 02-RETURN of the kit. One worker, two CPU threads, 1,500 s in total with every start, failure, rehearsal and check counted by `clock.py`; no model work after 1,200 s; 300 s kept for audit and packing. Used before this freeze: see LEDGER.jsonl. No secondary analysis is dropped by a limit of ours; if time runs out the missing part is named.

**Question.** After two coherent wrong receipts passed the real gate, can the graph keep or restore the useful part of a mixed lesson, correct the wrong part, and help new stories after a restart without a teacher?

## Known before
Archive checks 7 of 7 equal. The e0 cost difference is resolved: the composition (L11,L11) belonged to the slot the lesson did not teach, so it was disabled; native cost 6 is right, 3 needs the full table. Not a model bug. Rehearsal on another seed (2 episodes): the whole chain runs, disk and memory agree, and in 2 of 4 mixed lessons no story of the bank could give a second source for the disputed slot. Nothing was tuned on it; the opportunity test stays as first written.

## Panel
Eight episodes in four twin pairs. Twins share a slot pair, not a story. Two slots per episode, three candidate values each (two if the key is its own mirror), so up to nine complete worlds, all kept.
- Per episode: 1 prior, 4 menu stories, 3 unscreened stories from a separately seeded pool, 48 siblings (36 with an answer, 12 without). One family per story; no family name set and no wording of 01.1 to 01.6 or of the rehearsal.
- Opportunity test, evaluator only, on true links, no selector score: the prior touches both slots, and with one menu story the real gate admits both slots in the true world and in at least one world with exactly one slot wrong. The other three menu stories and the unscreened ones are the first in hash order that touch a slot. All refusals are logged. Tags: earner, touch, unscreened.
- Siblings: consecutive blocks of one seeded draw under the length law of 01.6, accepted only by the study's own rule. Nobody looks at slots, old answers or gains. 48 was kept because the rehearsal showed 10 and 11 slot-sensitive supported siblings among 18 (rule: 96 if below 6).
- People are renumbered by a sealed permutation before the reader or a selector sees a story.
- Sealed answers to other endpoints: the family tree for people of the chain, the reference table on true links for the added people. Where the tree and the table disagree the tree counts; the number is reported.

## Lessons
Through the real gate, menu story chosen again after a changed first receipt: true; both receipts from one false world (all false worlds); prior alone false; menu story alone false. Mixed = both slots admitted, exactly one wrong. Primary set = distinct mixed lessons.

## Questions
First: ranking of 01.6 on 3 unused menu stories and 3 unscreened ones. Eligible = every world with the lesson predicts one definite term y, and some other world a different definite term. If none is eligible, up to 24 other connected ordered endpoints per story, fixed hash order independent of numbering, same ranking. Second: `diagnosis.second` over the bank without the roots already used, the same extension if empty. STOP if nothing remains. The first choice and the second choice for every possible reply are locked before a reply is opened. The extension is available to R, H and V alike; standard-only results are reported beside the total.

## Arms
N, U, K free. B bit and bundle removed (immediately, and after the next gate pass). D the bit as a durable challenge. T the ordinary term. R at most one more ordinary term, fresh two-root gate on the two new terms only. H as R with the second story by hash; also its uniform expectation; the first question by hash and uniform. V both observations of R, replacement disabled.
In the experimental view a disputed lesson is withheld; an original value survives only if every maximal set of original receipts that fits the live challenges still admits it. Compatible replies change nothing and upgrade nothing.
**Conservative view** for every arm: enumerate all maximal consistent sets of the live observations, gate each, and answer only if all of them give the same definite answer.
**Ours, exploratory, outside the decision:** C, after a non-contradicting reply the spare question goes to a lesson slot the first one could not expose (control Cv without replacement). E and E+, if the live observations rule out one slot by itself, only that slot is taken away (E with T's observation, E+ with R's). T preview, the one-source value, shadow only.

## Checkers
Truthful; 5 % at each of two stages as four weighted histories with a prelocked false term, the bit derived by equality, the second choice made again on each branch; common failure: both replies follow one false world, all false worlds, mean and worst. Expected beforehand: under the common failure R does worse than V, because the gate counts families, not checkers. All replies share one checker, so nothing is ever promoted.

## Store
Isolated candidate b3551ea, imported read-only, with a new adapter (`disputes.py`). Receipts and challenges are root-bound observations with a stored role; one family gives one question and one vote; the gate recomputes from live records at every pass; rules carry the digest of the live evidence and are not served after it moved; the candidate stays `proposed` under its own origin. Every mixed lesson and the matched clean one for R and V: learn, challenge, ask, gate again, ask, rebuild in the opposite order, withdraw the last fresh source, late copies, ask, untouched control copy, ask. A new process per step; the asking process has a teacher that raises.

## Scores and decision
A sibling counts once per lesson; mean over the mixed lessons of an episode, then over the episodes of a pair. Net = change in right minus wrong; unsupported acceptances are counted separately and are harm.
**Informative pair:** at least one contradicted mixed lesson, and at least one sibling whose answer differs between V and the matched clean lesson. A pair where R regains nothing is informative and not positive. Uncontradicted and STOP lessons stay in the average as zeros.
**Expand** only if: all fixtures, store and leak checks pass; 0 teacher calls; at least three informative pairs gain and no pair loses; at least one changed-rule repair that carries a new right answer after restart; no loss and no new error of R against V on mixed and clean; no loss against U on clean. Fewer than three informative pairs: inconclusive. Never a production decision.
R minus V under truthful replies is largely "do two fresh true terms teach a rule", so its direction is partly built in. Therefore also reported: the funnel (lessons, contradicted, second question, slot earned, value right), good slot restored and changed rule repaired separately, R against N, U and the clean lesson, whether a contradiction came from the lesson or from a misread link, wrong-only lessons, and the safety results under wrong checkers.
Routing between fact and rule questions: not tested here.
