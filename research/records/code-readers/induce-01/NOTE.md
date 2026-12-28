# D3 Induce 01

**Verdict: D3 success as the brief defines it, at the integrated experimental level.** With the same code and the same first failure, different verified answers produced lessons with different content. It is not product compatible yet, and a simple rule does equally well.

| History (both seeds) | Rivals at start | Questions | Missing role found | Fresh validation |
|---|---|---|---|---|
| H1 | 3, abstains | 2 | first context | 14 of 14 |
| H2 | 3, abstains | 1 | second context | 14 of 14 |

- **Content follows evidence:** the required key, guard and probe all differ between H1 and H2. Renaming fields keeps the meaning.
- **Controls:** withheld failure, a contradicted answer, a removed ERGT relation and denied questions each gave no lesson.
- **Withdrawal:** removing the decisive answer brought ambiguity back, also after a restart and equal to a clean rebuild. A fresh revision restored the lesson.

**Baselines (correct of 4, questions used)**

| Method | Correct | Questions |
|---|---|---|
| Induction | 4 | 6 |
| Ask about each context alone | 4 | 8 |
| Fixed template, first context | 2 | 0 |
| Direct comparison, full requirement given | 4 | 0 |

Induction ties with the simple rule on correctness. It asked fewer questions, but validation then asked about every combination, so this is not a practical saving.

**Limits.** The roles and the family of possible keys were given in advance. The seeds repeat two scenarios. The answers came from a synthetic oracle. `lesson/2` cannot say which context is missing, so the result stayed a private record.

**Next decision.** Store an induced result as a scoped, revocable fact that the existing rule consumes (recommended), or define a new lesson form.

Elapsed 202 s of 1800 s. One runner fault was fixed and rerun; frozen readings did not change.
