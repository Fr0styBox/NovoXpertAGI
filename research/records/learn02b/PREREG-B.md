# LEARN02-B: can the graph choose where to spend one question, does learned geometry help, and is less help needed?

Local and private. Written after trials on design seeds and before the final panel was read by any reader. `panel.py freeze` hashes this file, the scripts and the data. Source: `design/OWNER-BRIEF.md`. Design advice: `design/FABLE-DESIGN.md`. LEARN02 (part A) has its own frozen file and verdict.

## Policy
- Input: scope, a rule table that lacks one rule (about 330 other pairs are absent too, and nothing marks the withheld one), checked observations, donors with readable relations and opaque IDs, budget. The code refuses any other field.
- Candidates: one pair and one word that would complete a failed derivation. All results are **selection within this single-rule family**. The policy is engineered, not learned.
- Belief: a rule that predicts another answer on a checked story is out. A silent rule is not refuted but earns no support. The rules with most support are alive. **Admit** one living rule with two supporting stories.
- Two scores, separate arms, never mixed:
  - `state`: the brief's score, the share of rule pairs with two known, different predictions.
  - `narrow`: the expected share of living rules that one answer removes. It was **added during design**, because on design menus `state` was worse than a random question: it ignores a donor that one rule explains and the others are silent on.
- Stop when solved, when no question scores above zero, or when the budget is spent.

## Panel (seed 72225101, gold relations, checked by `verify_b.py`, which shares no policy code)
Four rules: husband+daughter, brother+father, sister+father, brother+mother; reserves daughter+aunt, daughter+sister. The last three of the four are close relatives of each other. For each: two evidence states, the same menu {A, B, distractor}, where A settles state 1 and is idle in state 2, and B the reverse. Six menu orders. Controls: solved, ambiguous (no answer can settle it), wrong scope. 14 targets: 6 need the rule, 2 need it in another scope, 2 hold the reversed pair, 2 need nothing, 2 have no right answer.

**True by construction, so not findings:** a policy that ignores evidence is right in at most half of the reversals; a random question in one of three; a plain table with the same code ties with the journal. The panel shows that the mechanism runs. It cannot show usefulness.

**Natural menus (seed 72225103)** are the informative test. One checked story, then the next four as menu, nothing selected, up to 300 episodes for each of eight rules (the panel's four and part A's four). `derivable`: the full table can answer the stories. `raw`: any story whose ends have a relation word. An admitted rule is valued on chains of other families.

**Arms:** `state`, `narrow`, `freq` (the most frequent unknown pair, carried over to whole-story questions), `blind` (separation without evidence), exact `random`, `zero`, `told`, and `freq_native`: LEARN01's frequency rule with its own, richer question, "who is c to a for this pair". It asks for the rule directly and stores the first answer. On design data it was a strong rival.

## Readers
`ergt_identity`, `ergt_identity_noedge`, `arm_b`, four seeds each. **Paired intervention:** one substrate pass of the frozen ERGT reader, read twice, with its edge weights and with the same table on shuffled token positions. Everything else is identical. This shows reliance on the weights; damage from unusual input is a rival explanation. Four pairs cannot give p below 0.125.

## Ordered stream
The 14 targets of a rule in a fixed order, at most three questions for each task. `carried` keeps observations and rule, `reset` forgets after each task. Both start equal and the first learning request counts. Carried memory asking less is expected of any cache. What can fail: quality, questions on unanswerable tasks, wrong rules carried on.

## Decisions
| Claim | Positive pilot signal |
|---|---|
| Transfer | On the journal, after a new process and without a checker: at least 5 of 6 needing targets gained for at least 3 of 4 rules in both states, none lost, none newly wrong |
| State-dependent choice | `state` picks the right question in all 48 reversal episodes and stops in all 12 controls. `narrow` is reported by the same count; on design data it asked in the ambiguous and wrong-scope controls |
| More useful choices | `narrow`, derivable menus: right minus wrong admissions above both `random` and `freq` in at least 7 of 8 rules, a higher pooled net gain than both, and pooled right minus wrong not below `freq_native`. `state` is held to the same line. Otherwise not shown |
| Dependence on geometry | Shuffled weights give fewer net gains (`state`, reversals) in all four seeds, through changed relations |
| Reduced assistance | `carried` (narrow) asks less than `reset` in all four streams with at least as many correct and no more wrong |
| Reversibility | Every journal check true for all rules |

Gold relations are used for the first three and for reversibility. Served-reader results are reported beside them. Limits: four or eight dependent rules, synthetic kinship, one author, a perfect checker, exactly one missing rule. On 27 December 2026, before the freeze and before any result on final data, the owner lifted the 90-minute limit. The natural menus were then enlarged from 75 to 300 episodes for each rule. Nothing else was enlarged. The limit of two threads stays.
