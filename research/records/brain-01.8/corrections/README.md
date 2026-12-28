# Corrections to Brain 01.8

This folder is separate from the original record. It holds an internal review dated 2026-12-28, written after the frozen result: [2026-12-28-REVIEW-01-8.md](2026-12-28-REVIEW-01-8.md).

The frozen decision (inconclusive) and all original numbers are unchanged. The experiments added by the review (coverage questions, F3, joint planning and others) are post hoc, on data already seen. They are not part of the frozen result.

Corrections named by the review:

- **Readouts B and S:** section 3 of the note says that no right answer was lost. In the stress lessons without a check (stress/U) both turn one accidentally correct answer into an abstention. The numerical tables already record it.
- **The loss of D in e3:** it comes from an inferred inverse of a false link, which makes a wrong route of cost 3 that beats the correct route of cost 5. A reverse edge should propose a check and inherit the provenance of its parent.
- **The label `committed` on disk:** it means consensus across competing branches, not the commit rule G. The two differ in one e7 case under A and D, so both labels must stay explicit.
- **The clean-panel loss of W on 01.7:** this is historical evidence taken from the note. The review did not have the 01.7 archive and did not check it.
