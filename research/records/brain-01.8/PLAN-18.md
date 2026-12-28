# Brain 01.8 plan (frozen before the panel exists)

Follows 00-START-HERE of the kit. Draft and critique: DRAFT-18.md (critique adopted almost in full). One worker, two CPU threads, 1,500 s in total with every start, failure, rehearsal and check counted by `clock.py`. If time runs out, work is dropped in the order at the end and named.

**Question.** (1) With lesson states frozen, does hard selection among claims from one text location (B), conditional inverse completion (C) or both (D) help fresh siblings without losing valid answers? (2) Does disagreement between two solutions tell where a local reread is worth it? (3) What do E and E+ do when both slots of a lesson are wrong, and what happens under a shared faulty checker?

## Known before
All kit checks reproduce exactly. Declared development: the readout arms were run once on the already seen panels 01.4R to 01.7 (`pre/old_panels.py`), which showed J better than A on four of five. Rehearsal on another seed, 2 episodes, 52 stories: the chain runs, disk equals memory, two-wrong lessons do pass the real gate from screened stories. All 32 store and rule fixtures pass. Changes after rehearsal: a larger pool of stress stories (one episode had found none), one key error. No rule, arm or threshold was changed.

## Panel
Generator, length law, domains, opportunity test, family gate and selector of 01.7 unchanged. Seed `brain-018/panel`. Eight episodes in four twin pairs; 1 prior, 4 menu, 3 unscreened donors and 48 siblings each (36 with an answer, 12 without), siblings from consecutive blocks of one draw, nobody looks at damage or policy. No earlier wording or family. Baseline salt changed to `brain-018`.
**Stress donors, screened and labelled:** 2 per episode from 400 further draws plus what the main donors left over; both stories need both slots; the first pair in hash order that lets both wrong values of some world through the real gate on true links. Never in a menu or a bank. None found = recorded untested.
Limits: 60 slot pairs, 25 priors per side, 24 other endpoints per story, 300 wordings per story. All refusals logged.

## Replies
Three records per ordered question: direct link in the text, family tree (chain people), full composition on true links.
**Primary:** a reply to a challenge is given only if composition is definite and the tree, where it covers both people, says the same. Otherwise UNKNOWN, recorded and charged. Composition without a tree is given and tagged. **Receipts and sibling references keep the meaning of 01.7.** Kinds are counted for standard and for alternative questions separately. **Secondary:** the raw 01.7 rule with the same locks.

## Readouts, lesson states frozen on graph A
A 01.7. B kit `anchor_top`. C kit `triage` on A. D = B, then C. F fill all missing inverses. X abstain where A and its reciprocal part differ. S (neural control) one best source and target pair per anchor and slot, original scores, then the usual maximum over anchors.
**Ours, exploratory, outside the decision.** J: for two people together the best sum of the reader's own scores of a word and its declared inverse, against no link both ways (0); this is the best constrained reading under the reader's own rule; no parameter. Both directions often come from one anchor, so the sum is not two pieces of evidence. J also uses the given forms of the people; J0 is the control without them. Q uses J only where A and its reciprocal part differ. Reported against A and D on the same views with the same loss screen. A pass only nominates J for a new panel.
**M diagnostic, every story and the old e5 story (code test only):** the maximum over the mentions of one person in place of logsumexp on the original log pointers of the same forward. Exact labels, scores, margins, bound, runner-up and NONE. Each label that changes with a positive bound is diagnosed. The rebuilt original must agree with the reader on every story.
Changed answers under any readout stay in shadow. They are never stored and never a receipt.

## Lesson arms
N, U, K, B, D, T, V, H, R, C, Cv, E, E+ as in 01.7, and safe views.
**G, commit rule.** A value is committed only if every maximal consistent set of live observations gates it; in each set two origins support it whose own story is not in doubt (graph and reciprocal part agree in every world left by the receipts) and whose cheapest proofs use no excluded slot; no live observation excludes it; and all committed values hold together in one surviving world. The gate already demands two origins, so G is close to the conservative view and will refuse most repaired values. Reported: right slots refused and wrong slots blocked. Never a promotion: all replies share one checker.
**Input hold, shadow route.** A reply on a story in doubt is charged and treated as UNKNOWN. A rule is reviewed only when undoubted contradictions stand in two families.

## Disagreement as a pointer
Views: every sibling under each rule table that U, V or R serves. Trigger: A and its reciprocal part differ. Reported: share of not-right and wrong answers with and without trigger, and share of all errors that are triggered. True links are closed under inversion, so every link without a partner is an error somewhere; "share of pairs misread" is therefore not reported as a finding, only its kind (spurious, missing inverse, wrong word).
Candidates: links without a partner on a cheapest proof of A's answer, and derived inverses on a cheapest proof after completion. Disputed: all smallest sets (up to 3 pairs, ties kept, else all candidates, flagged) whose removal or completion changes A's answer. Recall: does a smallest true correction lie inside the disputed set; how many stories hold wrong pairs it cannot see.
Simulated reread (evaluator, oracle): disputed pairs replaced by the truth, answers solved again, against the same number of pairs from: links without partner anywhere, links on the proof (both exact expectation, or 300 seeded draws and flagged), lowest margin on the proof, lowest margin anywhere, and the whole story. Right answers broken are counted.

## Two wrong slots
Coherent false receipts from every false world, read links, real gate. Tier 1 the real flow (prior first, second story ranked in the menu); tier 2 any story first, the second ranked again after its reply; tier 3 all pairs without a selector. Only 1 and 2 passed a selector. Every distinct both-wrong lesson gets the frozen questions and all arms on the episode's siblings; lessons with a screened story are tagged. Synthetic fixture: the second wrong slot is never challenged; "not refuted, so keep" must fail and G must refuse.

## Checker
First and second reply each from the truth or from one of the false worlds, all combinations. A forecast of None is UNKNOWN; the effective wrong rate is reported. Five parts: both true, first false, second false, both from one false world, from two; and the false world that built the lesson. Mixtures at the same 5 % per reply: common (0.95 / 0.05) and independent (0.9025 / 0.0475 / 0.0475 / 0.0025). Noise touches challenge replies only. Also the noise histories of 01.7. All real replies share one checker, so production trust is never claimed.

## Store
Steps, fixtures and adapter of 01.7 for R and V on mixed and clean lessons, answers under A and D. The asking process is guarded from its first line by an allow-list; it holds the partial table and a small second solver, no full table, lock, forecast or reference; deliberate probes; unmatched workers counted. Withdrawal of the last fresh origin, late copies, rebuild, untouched control.

## End to end, secondary
Donors read with B, and with J: new forecasts, menus, locks and gates; and B with the endpoint menu of the main run held fixed. Reported apart.

## Scores and decision
Snapshots -> episodes -> pairs, equal weights; transitions with distinct cases. Net = right minus wrong; unsupported acceptances separately and as harm.
**Informative pair:** a contradicted mixed lesson, and a sibling whose answer differs between V and the matched clean lesson, both under D.
**Met** only if: at least three informative pairs gain for D/R over D/V and no pair loses; at least one changed-rule gain on disk disappears after withdrawal of its origin; no loss (right->open, anything->wrong, anything->accepted) of D/R against D/V, of D/R against A/R, on mixed and clean, and of clean D/R against A/U; store, guard and fixtures pass. Under three informative pairs: inconclusive. Also: does D lose a valid answer against A under any lesson arm. Unresolved checker harm = D/R below D/V or D/N on mixed or clean when both replies follow one false world; expected, so the best possible reading is "met, local". No winner is picked by score. Never a production decision.

## Order if time runs out (first dropped first)
End to end J; S; end to end B; hash and uniform questions; J, J0, Q. Never dropped: A to D with U, V, R, E, E+; reply kinds; stress; checker; store and guard; pointer.
