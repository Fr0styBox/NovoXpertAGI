# Brain 01.5: result

Offline, frozen before any fresh story existed, run once. Reader: NT3 `ergt_identity` seed 21101, frozen. Internal tests, not independent evidence.

**In one line:** withdrawing a source now removes every rule that rests on it, one question again taught rules that solved new questions without a teacher, and when a rule contradicts an old answer, one check on a claim that separates the two proofs, with the old answer as fallback, did better than always keeping or always replacing. That last result rests on few stories.

## Verdicts

| Claim | Verdict |
|---|---|
| A. Withdrawal by source | **Repaired in an isolated copy of the app's store.** On the stored bytes of 01.4 the old code keeps 16 of 16 learned rules after withdrawal, the repaired code 0 of 16. Not merged. |
| B1. Unassisted transfer | **Shown again.** Net gain 38 with one question per episode, 0 without rules, 0 after withdrawal, 63 if all rules were known. No new wrong answer, no answer to an unsupported question, no teacher call. |
| Trace against forecast | **Unresolved.** The same choice in 8 of 8 episodes, as in 01.4. |
| B2. What to do when a rule contradicts an old answer | **On natural readings with a correct restored rule and a simulated checker: ask, else keep.** 18.5 of 25 right; keep has 13, accept 11. Five stories improve, one gets worse, 15 stay the same. |
| The same question for rules learned in the panel | **Unresolved.** Only one such contradiction occurred. |
| Wrong rule on a right graph | **Not solved by fact checks.** Every reply is YES, so every policy defers. |

## A. The store

Base `b4a83ab`, candidate `b3551ea`, file schema `novoxpert.world.v2`. 265 changed lines in one file and one new test file with 16 tests. `STORE-DIFF-SUMMARY.md` describes it.

- Each record names complete support sets of canonical origins. The origin of a receipt comes from a local register, never from the record itself.
- Withdrawing a source is permanent for its origin in that scope. A renamed copy, a replay, a late delivery, a restart and a reversed order cannot bring it back. An unknown origin is quarantined. Two different payloads of one origin are disputed and inactive.
- A rule with another complete support set survives. An unrelated rule and the same origin in another scope are untouched.
- The twelve old branches: 16 rules alive before, 0 after withdrawal, 0 after a late copy under a third name; the unrelated rule is kept 12 of 12; equal to a clean rebuild 12 of 12. Removing only the original's name keeps the 16 rules, as it should, and removing its origin then takes them down.
- The new panel: 48 of 48 branches equal a clean rebuild. In 40 branches with a withdrawal 25 rules were alive before; the 5 left afterwards all have other independent support. All 160 late deliveries were refused or quarantined. No stale rule was served.
- One weakness of my own first version was found by the ordering test: a rule that arrived before its sources stayed quarantined for good. It now waits and settles. All 5,040 orders of seven events give the same state.

Limits: a dishonest register, or one source that claims to be two families, is not detected. Records of the old schema need the register once to be bound; 76 old records were unbound on opening. Older code refuses the new file on purpose.

## B1. Unassisted transfer

8 episodes, 136 new stories, 80 answerable targets and 16 without support, none dropped.

| Policy | net gain | new wrong |
|---|---:|---:|
| trace = forecast | 38 | 0 |
| separation, as run / averaged over ties | 18 / 17.5 | 0 |
| random question | 15.5 | 0 |
| no question, rules removed, or source withdrawn | 0 | 0 |
| best single question per episode | 42 | 0 |
| all rules known | 63 | 0 |

- 37 gains open a question that had no answer; 1 replaces a wrong answer.
- With the old answer kept, or deferred on a contradiction, the net is 37. The only contradiction in the panel was helpful: keep loses one right answer, accept and gate U gain it.
- A plain table with the same gate accepts the same rules in 32 of 32 branches. The store adds provenance and withdrawal, not better learning.
- Rules served in a second scope that holds another value would give 11 wrong answers, so the scope test could have failed.
- The one miss is e6: trace and forecast earned 2, another question 6. The 01.4R selector R chose that question. One episode, no claim.
- Without a prior (simulated) one question gives trace 35, forecast 35, separation 32, random 14.

Read this with care: episodes are chosen so that at least one question can earn a rule on true links. With right reading, a right rule must then produce gains. The panel shows that the whole chain works, not how often such a question exists in the wild.

## B2. When a rule contradicts an existing answer

**Natural readings, simulated rule arrival.** 452 fresh stories of eight relations. Each rule class the winning proof needs was removed and put back. 1,587 questions opened rightly, 47 wrongly; 25 answers changed, in 21 stories: 11 repairs (8 stories), 13 breakages (12 stories), 1 wrong both ways. The planned minimum of five distinct stories each way is met.

At full coverage (a deferred case keeps the old answer), out of 25:

| Policy | right | with 5 % false replies | always false replies | checks |
|---|---:|---:|---:|---:|
| keep | 13 | 13 | 13 | 0 |
| accept | 11 | 11 | 11 | 0 |
| arbitrary emitted claim | 13.4 | 13.3 | 10.7 | 25 |
| claim on which the proofs differ | 18.2 | 17.7 | 9.3 | 24 |
| **alert first** (registered) | **18.5** | **18.3** | 14.8 | 24 |
| alert only, else no check | 17.5 | 17.3 | 13.0 | 14 |
| look-ahead (mine, exploratory) | 18.5 | 18.2 | 12.8 | 24 |

- **Registered question.** Alert first minus keep, in right minus wrong answers: +11, interval 2 to 22; with 5 % false replies +10.6, interval 1.9 to 20.9. Intervals resample stories. This is 5.5 more right answers, from five improving stories against one that worsens; an exact sign-flip test over stories gives p = 0.063 with a right checker and 0.040 at 5 %. Read it as support, not as proof.
- **The alert order itself is not shown to help.** Asking any claim on which the proofs differ already gives +10.3 over keep. Alert first adds 0.67, interval 0 to 2, from one story.
- With accept as the fallback the gain over keep is +11.1, but its interval (-6 to 29) includes zero. Keeping the old answer is the steadier fallback.
- Accept minus keep: -4, interval -26 to 18. "Never overwrite" and "always overwrite" are both poor rules.
- Look-ahead adds nothing over alert first. My proposal is dropped.
- The only loss comes from one claim that the study counts as false because the story does not state it, although it follows from the true links. Counted as true, the difference is +12. Five more claims cannot be settled from the stated links.
- A NO is acted on at once. Where a check answers at all, a false NO can break a right answer.

**After the result, exploratory:** most of the gain sits where the reader wrote a link and its inverse inconsistently. In those 14 cases the check ends with 13.5 right against 9 for keep. In the other 11 it ends with 5, against 4 for keep and 6 for accept, no better than chance. In that second group the always-false checker does as well as the right one, so the small gain there is not evidence that the check informs. The lean policy for the next test is: check if there is such an inconsistency, otherwise keep and mark as disputed. In all 25 cases the new proof is shorter than the old one, so proof length cannot tell repairs from breakages.

**Constructed challenge, separate.** 57 cases with planted faults. 25 are contradictions, 32 are the categories without two rival answers.

| Fault | contradictions | keep | accept | alert first, else keep |
|---|---:|---:|---:|---:|
| wrong link, right rule | 10 | 4 | 4 | 7 |
| wrong rule, right graph | 6 | 4 | 0 | 4 |
| both | 9 | 4 | 1 | 4 |

- Over all 25: alert first minus keep +6, interval 0 to 12; at 5 % false replies +5.5, interval -0.3 to 11.3, so not clear. The 25 use 18 different families. With an always false checker -4.6.
- With a wrong rule on a right graph a truthful check never decides. This needs evidence about the rule, not about the story.
- Two cells stayed empty and three hold fewer than four cases. "Repair" with a wrong rule on a right graph found no case in 1,194 families.

## Deviations and gaps

- 452 of 600 planned natural stories: the builder reached its time limit. It stops by time, before any reading exists.
- Fact checks are simulated from the reference. No person or live tool was asked.
- The restored rules are all correct, and their arrival is simulated. These are not learned admissions.
- No arm tests the support of the rule itself.
- The challenge search was widened once during rehearsal, on another seed.
- Cold runs and gate U are simulated in memory.

## Cost

22 of 25 minutes in the ledger, rehearsals and app tests included: store repair and its tests about 7, transfer 4, clash study 8, rehearsals and design 3. The recount took 36 seconds more, the look at the results afterwards a few seconds. One process, two threads, no network, no training, no push, no merge.

**Recount.** A second agent with its own solver, elimination, policies and SQL made about 35,000 comparisons: all scored rows and totals, 48 store files, 452 natural stories and 57 constructed cases. No mismatch. It toned down the verdict on B2 above and found that `trace_gains_by_rule_kind` in `metrics.json` counts 15 gains under two kinds; the real total is 38. The records are left as they were. Not checked: the reader itself, and whether anyone looked at the replies before the plans were locked, which files alone cannot prove. It used the project's word tables. Internal, not independent evidence.

## Proposal for the next step

1. Decide on moving the store repair into the app. It is tested but changes the file format.
2. Test the lean policy on contradictions caused by rules that were really learned, some of them wrong: ask only at a reading inconsistency, otherwise keep and mark as disputed. A second question about the **rule** (one more independent source) should be the alternative to the fact check, with equal cost.
3. Build episodes in which trace, forecast and R must disagree. Two panels in a row could not separate trace from forecast.
