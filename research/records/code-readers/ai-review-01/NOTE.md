# AI Review 01: result

**The frozen ERGT reader does not use the branch when it decides what a condition means.** On the balanced challenge both seeds answered only the "add member" cases, and every answer followed the operator alone: `in` gave present and `not in` gave absent, whether the update sat in "then" or "else". Each seed scored 4 of 8 answered, 4 of 24 overall, and 0 of 6 complete quartets.

**Likely cause:** the reader's training data has no `else` branch at all. It covers operator, negation and early `continue`, but every update is in the "then" arm or after a `continue`. The earlier perfect J results are therefore limited to those forms.

**Next decision:** approve one small native training run on original synthetic code that crosses operator, branch and distance. Details are at the end.

All reviews here were made by AI agents. There was no human review.

## 2. Shortcut challenge (frozen J)
| | Seed 22201 | Seed 22202 |
|---|---|---|
| Answered | 8/24 | 8/24 |
| Correct, all rows | 4/24 | 4/24 |
| Complete quartets | 0/6 | 0/6 |
| Write and augment cases | 16 abstentions | 16 abstentions |

Each single-cue shortcut scores 12 of 24 by construction. Abstaining on write and augment is correct behaviour, because they are outside the reader's profile.

## 3. Synthetic curriculum
| Arm | Length, development | Longer paths | Side branches | Reversed syntax |
|---|---|---|---|---|
| Frozen ERGT + linear head | 48/48 | 48/48 | 48/48 | 0/48 |
| Word-window control | 48/48 | 48/48 | 48/48 | 0/48 |
| ERGT, edges permuted, refitted | 48/48 | 48/48 | 48/48 | 0/48 |
| Untrained ERGT | 36/48 | 12/48 | 24/48 | 0/48 |

A real ERGT checkpoint supplied the states and only a 585-coefficient head was fitted. **ERGT ties a trivial control**, so this task shows no ERGT advantage. The exact path solver is supplied by the kit, not learned. Every arm fails on the unseen reversed syntax.

## 4. Exploratory probe: is the branch in the ERGT state?
This was added after seeing the challenge result, with rules fixed before the run. It uses original synthetic code and given endpoints, so it tests the representation and not end-to-end reading.

| Arm, same small head | Familiar distance | Update further inside the branch |
|---|---|---|
| ERGT 22201 | 191/192 | 30/48 |
| ERGT 22202 | 190/192 | 26/48 |
| ERGT 22201, edges permuted | 182/192 | 28/48 |
| Untrained ERGT | 166/192 | 31/48 |
| Local window, no ERGT | 144/192 | 24/48 |

- **Positive:** at familiar distances the frozen ERGT state does carry branch information, well beyond the local window. A small head can recover it.
- **Negative:** it does not carry over to longer distances. All arms are near chance (24/48), and no ERGT arm completed more than 1 of 12 quartets.
- The preregistered condition for crediting ERGT edges was not met.
- On the 24 challenge rows the refitted heads scored 16 and 10, against 24 for the local window. The window succeeds there because `else` sits right next to the update.

## 6. Graph loop
- A disposable V3 journal holds AI reviews, ERGT predictions, static checks and synthetic truth as separate kinds of record. Disagreements are stored as disputed.
- The graph recorded a question before its answer existed: does J use the branch? It named two rival explanations and the form that separates them. A new function then gave "present" from J and "absent" from the static check, which supports "operator only".
- Withdrawing one source blocked its dependent records. Restart was identical, a clean rebuild matched and unrelated records survived.
- The question template and its two rivals were written by me. The graph selected the test form, not the hypothesis.

## Recommended next step
Train the ERGT reader itself, not only a head, on original synthetic functions that cross operator, negation, branch and distance for add, write and augment. Hold out whole distances and name sets. Success means complete quartets at unseen distances, and beating permuted edges, an untrained ERGT and the local window by at least 10 points. If ERGT cannot beat them, that is evidence against using its edges for control scope.
