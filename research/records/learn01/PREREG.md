# LEARN01: does one learned rule change decisions correctly on other stories?

Written before any story was read by ERGT for this test. `prepare.py freeze` hashes this file, the scripts and both data manifests. A real run stops if any of them changed.

## Question

The graph lacks one composition rule. It cannot answer a donor story, asks one question, and a checker answers from that donor story. Does the taught rule then give correct answers on other stories, with relations read by the trained ERGT reader through the application?

## Terms

- **Word rule:** two relation words and their result, for example (daughter, sister) gives daughter. This is the unit the application stores and matches. It does not generalise over gender: (son, sister) is another rule.
- **Needs the rule:** on the gold relations, removing the rule changes the application's decision.
- **Supported relation:** a relation that was confirmed in the journal. Only these are used.

## Sources

| Item | Source |
|---|---|
| Relations | ERGT kinship reader, seed 21101, home `<WORK>\opt06\ergt-home-v2`, through the application's `read`, commit `703c157` |
| Background | 16 type rules derived from the NT3 training proof states, spelled out as 64 word rules, minus the withheld one |
| Withheld | Ranks 1, 17, 33 and 49 of the word rules by frequency in the training proof states: (daughter, sister), (sister, mother), (son, grandfather), (father, father) |
| Question | `composition.question` on the donor's supported relations. It may name any pair of known words. No application command offers this yet, so a script calls it |
| Answer | The donor's family record, from the story generator's family tree. It looks for a, b, c with those two relations and reports who c is to a. It has no composition table and no record of a scored story. It answers only if all cases in that family agree |
| Gold | The generator's stated relations and the tree relation of the question |

The four rules follow from the arithmetic rank rule. Before it was fixed, only structural counts of how often generated stories need each rule had been seen, with no reader involved.

## Stories

**Fresh, primary** (`main`, new seeds 71224001 to 71224003):
- For each withheld rule, at least 16 scored stories need it in unseen wording and at least 6 in seen wording, with 2, 3 or 4 relations. A story made for one rule can also need another and then counts for both.
- 12 further stories need none of the four rules, and 12 have a link removed, so abstaining is right.
- 24 donor stories, never scored, seen wording, 3 or 4 relations: 4 needing each rule and 8 needing none, in random order.
- "Unseen wording" means that every sentence template is absent from the reader's training file. "Seen" means that every one is present. No fresh story shares its sequence of sentence templates with any training, validation or earlier evaluation file of the study. Relation chains do recur; `manifest.json` gives the count.

**Legacy, secondary** (`legacy`): old development stories with 2 to 4 relations that need one of the rules, with the same donors. The project has seen these stories. They are never pooled with the fresh ones.

**Correction to the earlier replay.** `TESTS_02.md` calls 70 of its 93 stories "novel wording". That split is the study's tuning split. The checkpoint used here was trained with `template_split: none`, on the whole training file. Only 12 of those 70 contain a sentence absent from that file. This test therefore does not use that label.

## Arms, never added together

| Arm | Relations | Confirmed by |
|---|---|---|
| `as_read` (primary) | ERGT, errors included | Automatic acceptance, named `auto-accept-unchecked` |
| `gold_checked` | ERGT, only those equal to gold | A gold comparison. Missing relations are not added |
| `gold_graph` (ceiling) | Gold, stored as a fixture | A gold comparison. No reader |

The donor's relations follow the same arm.

## Procedure for each arm and rule

1. Teach the 63 other rules. Ask every scored story.
2. Take the donors in order. Skip a donor that the graph answers, or that has no chain at all. Ask one question per remaining donor and stop at the first answer, after at most five questions.
3. Teach exactly what was asked and answered, even if it is not the withheld rule. A wrong question or no question stands as the result.
4. Ask every scored story again, then again in a new process.
5. Withdraw the rule and ask again in another new process.
6. On separate copies: teach the lesson in another scope, and teach an irrelevant true rule, (son-in-law, daughter) gives granddaughter.
7. If the graph did not learn the withheld rule, also teach it by assignment. This `assigned` result is a diagnosis of transfer and never counts for the graph.

**Comparisons**
- **Questions:** a frequency rule inside the story, a frequency rule over all donor stories limited to the graph's own candidates, and a uniform random choice among those candidates. All get the same donors, checker and budget.
- **Plain table:** the same solver on a Python list and dictionary, without a journal.

## Decision rules

An answer on a story without an answer counts as wrong. A conflict counts as abstaining. All verdicts are given per arm.

**1. Transfer** (primary: `as_read`, fresh stories, unseen wording, all four rules, a rule not learned counts as no gain)
- **Supported:** at least 75% of the needing decisions go from not correct to correct, at least 3 of 4 rules reach 60%, at most 1% of all scored decisions go from correct to not correct, and at most 5% become newly wrong.
- **Not supported:** below 40%, or no more gains than losses.
- **Partial:** anything else.

**2. Question choice** (each decision that needs the rule and has two or more candidates, donors and scored stories; on scored stories the question is only recorded)
- **Better than frequency:** more hits than the better frequency rule, exact two-sided sign test below 0.05. The reverse is reported as worse. Otherwise no difference is shown.
- The number of rules whose first question was right is reported beside it.

**3. Persistence:** the restart must equal the answers after learning, and the withdrawal must equal the answers before it, for every story and every recorded detail. One difference is a failure. A lesson in another scope must change nothing.

**4. Plain table:** any decision that differs from the graph is reported.

## What each result would and would not support

| Result | Supports | Does not support |
|---|---|---|
| Transfer supported | A rule obtained from one checked donor story gives correct decisions on fresh stories, with ERGT's own readings | That ERGT learned anything: its weights do not change. That a rule was discovered: it was withheld. Superiority over another reader or solver |
| Only `assigned` transfers | Storage and reuse work, the question does not | Learning led by the graph |
| `gold_checked` much better than `as_read` | Reading errors limit the use of a rule | Any statement about use without a gold checker |
| `gold_graph` complete | Nothing about ERGT. The needing stories were selected so that the full table answers them | Quality of the graph |
| Plain table equal | Accuracy comes from the solver and the table. The journal adds storage, scope, restart and withdrawal | A gain in accuracy from the graph |
| Question better than frequency | The question rule on these generated stories | Other domains |
| Persistence exact | The journal's behaviour on this machine | Concurrent users |

## Limits known beforehand

- One reader seed, generated stories, marked names, given genders, one relation domain, four rules. A story counted for two rules is not two independent stories.
- When the graph's candidates tie, the application takes the first pair in alphabetical order.
- A checked answer for one family need not hold in general. A son's grandfather can be a father or a father-in-law. A wrong general rule is possible, and its harm is counted.
- The pipeline was tested with stub readers on panels from other seeds. In those tests the graph often asked for a rule other than the withheld one. After that, the rule that skipped donors with a single candidate was removed and the frequency rule was made stronger. The question rule itself was not touched.
- Donor stories were enriched with stories that need the rules, so the number of questions needed in ordinary use would be higher.
