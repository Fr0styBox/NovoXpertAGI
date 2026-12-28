# LEARN01 | result, 2026-12-24: partial
Design: PREREG.md, frozen 21:01Z, before any ERGT reading for this test.

**Primary arm (ERGT readings accepted unchecked, 136 fresh stories, unseen wording).** 50 of 68 decisions that needed a withheld rule became correct (73.5%). The registered line for "supported" is 75%, so the verdict is **partial**. A separate recount from the raw answers agrees.

| Withheld rule | First question | Learned | Needing decisions gained |
|---|---|---|---|
| daughter+sister | right | yes | 16/16 |
| sister+mother | right | yes | 16/16 |
| father+father | right | yes | 17/18 |
| son+grandfather | wrong | no, another rule was stored | 1/18 (16/18 when the harness assigns the rule) |

- Same gain with relations checked against gold (50/68). With gold relations: 52/68.
- Restart and withdrawal: exact in every episode. A lesson in another scope changed nothing.
- Question choice: 30 of 71 against 37 for a frequency rule, p = 0.43, no difference shown. On son+grandfather 0 of 22 against 22 of 22.
- Plain table: the same decision everywhere.
- ERGT read 103 of 112 scored fresh stories exactly. Two stories without an answer got a wrong answer before and after learning, from misread relations.

**Legacy panel (43 old stories, secondary, never pooled).** The same three rules were learned: 36 of 36 needing decisions gained. son+grandfather was not learned: 0 of 8. The frozen scorer stopped on this panel with a division by zero, because the panel has no fresh decisions. `score_legacy.py` guards that one denominator; it was written after the main result and changes no count.

**Limits**
- "0 lost, 0 new wrong of 448" is weak evidence of safety: a new rule can hardly remove a correct answer in this solver.
- The rule stored for son+grandfather, (nephew, grandfather) gives father, is not true in general. The panel hardly exercises it.
- No other reader was tested, so nothing is shown about ERGT's own contribution. Its weights did not change.
- The graph showed no gain in accuracy over a table. Donors were enriched. One reader seed. 110 of 136 fresh stories reuse a relation chain seen in training.

**What follows.** Storage, reuse, restart and withdrawal of a rule work with real ERGT readings on other stories. The question rule does not beat a simple one. Next: LEARN02.
