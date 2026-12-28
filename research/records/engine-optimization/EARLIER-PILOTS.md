# Earlier engine pilots (clean summary)

**Verdict as recorded:** leads, not adoption decisions. Only the frontier closure was adopted later, after the [equality and timing study](README.md). December 2026.

This page is a summary written for publication. The original notes and code are not here.

| Idea | Result | Decision |
|---|---|---|
| Relax only changed nodes in the closure (frontier) | 208 development problems: 455.8 to 315.8 s, outputs byte-equal. By problem length 19 to 49 % less time. Peak memory unchanged | Studied again and adopted |
| Return only what the decision needs (lean output) | Peak memory 862 to 785 MiB, equal decisions on eight requests. Interleaved timing 16 to 42 % less CPU time. Timed in separate single runs it was 0.9 % **slower** | Not adopted. The output lacks three fields that the reader needs |
| Reuse blocks between requests | 6 blocks reused, 90 recomputed over three edits | **Rejected** |
| Shortcuts for identical blocks | No gain on short rows, timed out on the long one | **Rejected** |

**Lessons.**
- **Do not add savings together.** The pilots used different baselines, and one "reference" already contained the frontier.
- **Look at where the time goes first.** Kinship reading never calls the closure, so the frontier cannot speed it up.
- **Noise can look like a gain.** One long input got 13 % faster although no block was reused.

**Limits.** One machine, one thread, mostly one run per problem.
