# Amendment to Branch Reader 02 | written after D-01, before any 02 code
1. D-01 far is more than 10 points below E-01 in both seeds. The plan then selects N as the control. I override that: run **E x2 and D x2**. N is a +-3 window reader (gate G3) and cannot read scope, so beating it is not informative. D is the control that can falsify the geometry claim.
2. Check C2 is done (work/knock01): reachability 100%, marker knockout 11.2 and 9.1 points. The stop rule does not fire. C1 on the new panels still has to run.
3. Report D with its edge mass per panel. If D's mass on test rows leaves its training range, the comparison is flagged.
4. Budget from measured cost: 420-585 s per fit with evaluation. Four fits need up to 40 minutes. Start them in the first 25 minutes of the session.

## Additions from the Recovery-E17 note | before any 02 code
5. Report complete **quartets** (operator x branch with negation held fixed) next to complete octets.
6. Score an ordinary `ast` parser on every panel as a separate reference. It is not an arm.
7. All arms keep the same geometry penalty weight, decoder, rows and steps. Log the penalty per arm.
8. **A tie is not proof of absence.** This overrides plan sections 5 and 6 where D is within 10 points of E: report "added benefit of induced geometry unresolved in this small pilot". Stop rerunning this design, but do not state that edges are unnecessary.
9. Given endpoints stay primary for cost. Claims stay limited to that. Endpoint binding and end-to-end quartets are the next reader question. The Transformer and local-window readers are left out for budget, so no claim of overall utility against other readers is allowed.
10. A second track does not have to wait for the reader: with fixed, verified input, test whether one scoped fact changes an unseen decision correctly, causes no unrelated harm and withdraws cleanly. Do not credit the learned reader for it.
