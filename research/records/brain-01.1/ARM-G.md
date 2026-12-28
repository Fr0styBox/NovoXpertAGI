# Arm G: re-reading where the graph finds a contradiction (preregistered, coordinator's proposal)

Runs on the stories of NEXT-RULE.md (same captures, same calibration and scored split), with its own verdict. Written before any of those stories exists. F and G are two hypotheses on one panel, so each primary test uses alpha 0.025.

## Rule
1. **Flag.** An emitted relation (a, r, b) is flagged when no relation from b to a was emitted, or when the emitted one has a type other than the declared inverse of r. The flag reads emitted relations and the declared inverse table only.
2. **Try.** For a flagged relation with anchor t, four re-readings from the raw capture: its source mention or its target mention, and +0.20 or -0.20 log-odds, on four cells (worlds 0 and 4, both directions). When both directions are flagged as a pair, each is tried on its own. The bound is the bound of arms D and F.
3. **Keep.** A re-reading is acceptable when it leaves fewer flags than before, creates no new flag, and changes no relation that was not flagged, except the reverse of the flagged one. Among acceptable ones: fewest flags, then fewest changed relations, then the fixed order source+, source-, target+, target-. None acceptable: the raw reading stays.
4. Flags are handled in order of (anchor, source, target), at most six per story. The accepted deltas of a story are applied together to the raw cells, never on top of a read result. A cell is changed at most once. If the joint reading has more flags than the raw one, the raw reading stays.
5. The contradiction test selects a reading. It is not evidence: no relation becomes supported by it.

## Controls
| Arm | Definition | Question |
|---|---|---|
| G-down | Geometry untouched. Every flagged relation is removed before the solver | Is a filter in the graph enough? |
| G-inv | Geometry untouched. For a flagged relation with no reverse, the reverse relation is added from the declared inverse table (given genders). Incompatible pairs are both removed | Is completing the graph enough? |
| G-rand | Steps 2 to 4 on as many unflagged relations of the same story, drawn with seed 73210005. A re-reading is acceptable when it changes the reading and creates no flag | Does the place chosen by the graph matter? |

## Test
Counts per story as in NEXT-RULE.md section 5 (`net` against arm C).
- Primary: stories with net above 0 against below 0, exact two-sided binomial, alpha 0.025.
- Credit to geometry also needs G better than G-down **and** better than G-inv, each paired by story on `net`, exact sign test p < 0.05, and the harm limits of NEXT-RULE.md 5(d).
- G against G-rand shows whether the place matters.

| Verdict | Condition |
|---|---|
| supported-on-this-panel | all of the above |
| graph-suffices | G, G-down or G-inv passes the primary test, and G does not beat both graph controls |
| contradicted | the primary fails with at least 40 flagged stories |
| inconclusive | fewer than 40 flagged stories, or the budget ends |

Calibration (100 stories) is a harm screen for G exactly as for F. It runs even if F stops at stage 0. Nothing is tuned on it.

## Limits known beforehand
- In the study's archive only a fifth to a third of all emitted errors carry such a flag. A relation missing in both directions is never flagged.
- One anchor usually states a relation and its reverse, so both can be wrong together and stay unflagged.
- The inverse table is knowledge about kinship. The rule needs another consistency check in another domain.

## Expectation
G repairs some flagged errors. G-down or G-inv does as well on false relations, so "graph-suffices" is the most likely verdict. A different result would need recovered missing relations that G-inv does not recover.

## Clarifications, before any reading of these stories
- Step 3, "changes no relation that was not flagged": every raw relation without a flag must still be emitted, except the reverse of the flagged one. A new relation is allowed when it creates no flag.
- "Creates no new flag" compares flagged relations as (source, relation, target).
- Decisions use the reader's typed solver, as in PLAN-11 section 7. Verified means that the story's stated relations, or their inverses, contain the emitted relation.
