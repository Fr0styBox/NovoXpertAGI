# LEARN02-B results (27 December 2026)

Verdicts follow the frozen PREREG-B.md.

| Question | Result | Numbers |
|---|---|---|
| Does the chosen question change with what is known? | Yes, by construction of the panel | 48 of 48 reversals for both scores. When no question can help, `state` stops in 12 of 12 cases and `narrow` in only 4 of 12 |
| Are the chosen questions more useful on natural menus? | **No** | `narrow` wins 5 of 8 rules (7 needed). Right minus wrong admissions: narrow .917, random .871, frequency .857, `state` .592 |
| Does the learned rule transfer to other stories? | Yes, 4 of 4 rules | through the journal, in both evidence states |
| Restart, stale answer, withdrawal | Exact, all 68 checks | separate processes |
| Does the reader rely on its geometry? | Yes | net gains 228, 204, 228, 180 with its own edges and 0 four times with shuffled edges |
| Does memory reduce questions? | Yes, as any cache would | served reader: 8 questions in the stream against 53 when it forgets, same 36 correct answers |

## Reading the negative result
- LEARN01's direct question ("who is c to a for this pair") has a higher net value (6.21) than `narrow` (5.98) but a lower share of right minus wrong admissions (.716 against .917).
- `state`, the score in the owner's brief, is worse than a random question on natural menus. It ignores a donor that one rule explains while the others are silent.
- The best possible choice gives .978, a random question .871. The room for clever choice is .107 with one missing rule, and `narrow` takes .046 of it.

## Limits
- Without edges but trained that way, the reader reaches net gains of 228, 198, 210, 120: near ERGT in three of four seeds. The zero under shuffling shows reliance, not that geometry is irreplaceable. Under shuffling no story is read exactly (0 of 84) and even a told rule gains almost nothing, so damage from unusual input is not excluded.
- Four pairs cannot give p below 0.125.
- The policy is engineered. Nothing here is learned by a network.
