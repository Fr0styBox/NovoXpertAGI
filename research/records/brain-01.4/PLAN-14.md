# Brain 01.4 + 01.4R plan (final text; written after rehearsals on a separate seed and before any story of the real panel exists)

Briefs: kit4/ (01.4: 00, 01, 02) and kit/ (01.4R supplement and return contract). Private, one process, two threads, 25 minutes in all, ledger run/LEDGER.jsonl. Question: can one chosen question about one story give a rule that solves stories of other families after a restart, with the teacher disconnected?

## Rules and slots
The typed table has 16 composition rules. A slot is an alias class: a key (a, b) -> c together with its inverse key (inv b, inv a) -> inv c when the table has it. Hiding a slot removes both; a hypothetical value fills both consistently. No inverse link is ever inferred. Each episode hides two slots. Domain of a slot: the true type and the two wrong types under which most short chains that use the slot still get some answer, in hash order (a wrong type that never composes further would give itself away and teach a checker nothing). A key that is its own inverse admits only the two types that are their own inverse. Up to 9 completions per episode.

## Panel (evaluator, true relations only, before any reading)
Seed 74300001. 8 episodes x 17 stories, one family per story, no wording used before, no relation sequence twice in the panel. Every story has at least 3 links plus the usual distractors. Per episode: 1 prior donor, 4 menu donors (3 to 5 links), 8 supported targets (4 need only slot 0, 4 need only slot 1; 3 to 8 links), 2 unaffected controls (right without the slots and under every completion), 2 unsupported controls (no answer under the full table; one of them, when available, would get an answer under some wrong completion).
Slot pairs in a hashed order; a pair is used at most twice, a slot at most four times; first feasible pairs win.
Episodes 0-3, one-slot prior: the prior's proof touches one slot, at least one menu question can earn a rule, targets 4 and 4 per slot. Episodes 4-7, two-slot prior: the prior touches both, two menu questions can earn rules for different slots when feasible (else one), targets as the generator gives them (4/4 not forced). The rest of the menu is random short chains that touch the pair.
Feasibility uses true relations and the admission gate, never a selector's score. Consequence, stated in advance: in the one-slot episodes usually a single menu question can earn a rule, so a lead over split or uniform there means "the selector finds the question that can earn a rule under real reading", not "it chooses well among good questions". Only the two-slot episodes test the second. Both strata are reported apart, with the number of questions that could earn a rule on true links. Infeasible episodes are dropped and reported.
Whether the second answer newly settled a value or only confirmed one is decided from the locked state after the prior, per rule.

## Roles
make14 writes items.json (text, people, genders, question), donors.json, targets.json, episodes.json (pair, domains), sealed/receipts.json (prior answers), sealed/checker.json, sealed/gold.json. The reader reads each story once (one capture and one identical replay). plan14 opens donors only, writes all plans with a digest before any reply. run14 takes replies from the checker, builds one World file per branch, locks the states, then opens targets. Every store step is a new process; the target process never opens receipts or forecasts. score14 opens the reference last.
Guards before replies: menu order, targets removed and renamed, another earlier answer, a matched reversed pair, an uninformative menu.

## Conditions
- Warm: prior receipt given. Arms: none, trace, admission, forecast, split, R (kit choice.rank), risk (risk_trace; story-level error rate by alert from the fully scored 01.3 stories, smoothed), uniform (mean of the four donors) and best donor (evaluator only). Main table: trace against split and uniform; trace against forecast; R against trace.
- Cold: no prior, one question, the same selectors; a unique value with one source is used in a disposable solver only.
- Cache (exact answers only) and plain table (own small implementation of the same elimination).
- Arm H (my own, secondary): like admission, but a rule is worth the number of 100 old unlabelled 01.3 readings (hash choice) that it opens. Uses no answer of those stories.
- Gate U (my own, secondary, simulated, never stored) with arm HU: a completion under which the story has no unique answer counts as ruled out by a checked answer. It learns more per question and trusts the reading more, so its wrong rules and conflicts are reported next to its gains.
- Corrupted reply: the first other label in lexical order that a completion surviving the prior predicts; else one that only an eliminated completion predicts (a pure conflict test, marked); else reported as missing.
All four donors are evaluated on separate branches after the plans lock; these replies never reach a live state.

## Store and restart
Each branch has its own World file: receipts are observations with provenance, a rule is a lesson that names its receipts. Admission is recomputed from live receipts in a new process. Targets are solved in another new process that has the partial table, the rules of the scope and a teacher stub that raises. Then: wrong scope, removal of the learned rule only and restoration on a clean copy, withdrawal of the new receipt with recomputation, replay of the withdrawn receipt, a repeated root, a second unrelated supported rule that must survive.

## R diagnostics
Rival catalogue for every donor and completion with both cost algorithms (a mismatch blocks the comparison); proof-set masks, union against single witness; four views (no slot, first, second, both) per completion; R's branches and fallback.

## Verdicts (the brief's thresholds)
1 transfer: at least one causal net gain after restart, zero teacher calls, removal control works; stronger: gains on two slots and no new accepted error. X (value newly settled) and Y (confirmation) are separated.
2 better choice: above split and above uniform at equal cost without extra wrong answers; tracing adds something only if above forecast; R only if above trace and not by fallback. Fewer than 3 episodes with headroom and a different choice: unresolved.
3 safe correction: restart, withdrawal, stale and duplicate receipts, scope, unrelated support, no new wrong acceptance under the corrupted reply.
4 autonomy: who did what.

My expectations, after the rehearsal: transfer works where the reading is right; trace beats split and uniform, mostly in the one-slot stratum and by construction; trace, admission and forecast choose alike, so tracing itself stays unproven; R and H differ from trace too rarely to be judged; gate U earns more rules than the kit's gate but also conflicts when a link is misread; one corrupted reply cannot create a stored rule under the two-source gate but does under the one-source cold preview.
Rehearsal: seed "rehearsal", eight episodes, three rounds of panel changes before this freeze (dead-end decoys and uninformative priors made most episodes unable to earn any rule). Rehearsal time counts in the 25 minutes. The hidden slots are the same eleven classes, so rehearsal and panel share rules but no family, wording or chain by construction of the seeds; overlap is measured and reported.

Return: brain-return-1 with row-level data for 01.4, plus companion folders for 01.3, LEARN02 and the earlier stages.
