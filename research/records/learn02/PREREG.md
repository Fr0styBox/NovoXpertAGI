# LEARN02: can the evidence graph find a missing rule by elimination, and do ERGT's edges matter for it?

Local and private. Do not copy numbers from this folder into a Git repository. Written before any reader read a story of this test. `prepare.py freeze` hashes this file, the scripts and the data manifest. A real step stops if any of them changed. The stories are generated before the freeze and read after it.

## Questions

1. **Identification.** The graph lacks one composition rule. It asks donors only their own question, "who is c to a". Does elimination find the missing rule, and does that rule give correct answers on other stories?
2. **Edges.** Does the ERGT reader with its induced edge weights lead to more gained decisions than the same reader without them, and than Transformer readers?

## Terms

- **Word rule:** two relation words and their result. (mother, sister) gives aunt.
- **Hypothesis:** one word rule that would complete a failed derivation and give exactly the checked answer.
- **Needs the rule:** on the gold relations, removing the rule changes the application's decision.
- **Donor:** a story that the graph may ask about. Donors are never scored.
- **Right:** the admitted rule is the withheld one. **Wrong:** any other admitted rule, also when it happens to be true in the generator's trees.

## The readers, from the study's own files

Sources: `PREREGISTRATION_NT3.md`, `ergt_text/model.py`, `protocol/TUNING_NT3.json`, `run.json` of each run.

| Arm | What it is | Parameters | Chosen setting |
|---|---|---:|---|
| `ergt_identity` | ERGT, the reader that the application serves (seed 21101). Every token keeps its own state. The anchor reader receives the induced edge weights | 5,136,815 | rate 0.0025, physics weight 0.1 |
| `ergt_identity_noedge` | The same model, trained without edge weights in its reader | 5,133,711 | rate 0.0025, physics weight **0.5** |
| `ergt` | ERGT with neighbour transport. Token states also move along the geometry | 5,136,815 | rate 0.0025, physics weight 0.5 |
| `arm_b` | Transformer encoder, the same anchor reader, the same solver | 5,424,956 | rate 0.0005, dropout 0.3, 4 layers |
| `arm_a_s3` | Transformer trained end to end with an answer head **and** reading targets. Only its relation output is used here | 5,465,872 | rate 0.0005, dropout 0.3, 4 layers |
| `arm_a_s1` | Transformer trained on the answer only. **It has no relation output**, so it cannot feed a graph and is not read | 5,314,516 | rate 0.0005, dropout 0.3, 4 layers |

Shared by all: training stories, 16,000 steps, batch 32, word vectors, anchor reader with a window of three tokens on each side, four tuning settings, seeds 21101, 22307, 23509 and 24733.

**What is not equal**
- The primary pair differs in physics weight (0.1 against 0.5). Each arm got the setting that won its own tuning. The comparison is "each at its tuned setting", not "one switch changed".
- In both `ergt_identity` arms the token states do not mix. Without edge weights the reader therefore has no learned link between distant tokens except their distance. A gain from edges shows that this link is useful. It does not show that geometry is better than another kind of link. `arm_b` is the nearer test of that.
- ERGT was tuned over learning rate and physics weight, the Transformers over dropout and depth at one learning rate. The Transformers have dropout and about 6% more parameters. ERGT has a physics loss instead.
- `arm_a_s3` divides its training between two losses and sees the question after the story. It is not a pure reader.
- Seeds with the same number share the order of training stories, not the initial weights in any useful sense.

The primary comparison is `ergt_identity` against `ergt_identity_noedge`. The others are secondary and not corrected for their number: `ergt_identity` against `arm_b` and `arm_a_s3`, `ergt` against `ergt_identity_noedge` and `arm_b`.

**One path.** All readers are read by `read.py`: the study's modules, the digests of the study's lock file, one story at a time, two threads. `read.py check` must give the application's readings for the served checkpoint on 60 stored stories of LEARN01 and five new stories. Otherwise `read.py all` refuses to run.

## Stories

**Four relations, unseen wording, two distractor sentences, random order.** Fixed from existing results of the study before anything was generated. Share of correct answers in panel `t3` at four relations, seeds in order:

| Reader | t3, four relations | t1, two to four relations, no distractors |
|---|---|---|
| `ergt_identity` | .955 .935 .920 .920 | .967 .965 .942 .944 |
| `ergt` | .970 .960 .980 .975 | .976 .986 .985 .975 |
| `ergt_identity_noedge` | .870 .885 .830 .775 | .938 .933 .926 .911 |
| `arm_b` | .830 .875 .870 .845 | .882 .949 .914 .921 |

- `t3` is an evaluation panel of the study, not its validation file. Its validation file has no distractors. This choice favours a condition in which ERGT already did well, so question 2 asks whether a known reading advantage survives into learning, not whether one exists.
- Longer stories separate the readers more, but the application composes at most four relations.
- New seeds 72225001 to 72225007. No story shares its sequence of sentence templates with any file of the study or with LEARN01, and no sentence template occurs in the training file. Relation chains do recur. `manifest.json` counts them.
- **Relation sequences.** No scored story has the directed relation sequence of a donor, and donors and scored stories come from different families. Up to 10 of the 20 stories that need a rule have a sequence that no training, tuning or evaluation file of the study and no LEARN01 story has. Such sequences are rare for some rules: the search stops after 20,000 paths and the rest is filled from the natural stream. Gains on them are reported separately. If a rule has fewer than five, generalization to new sequences is unresolved for it.
- Needing stories and traps are drawn directly as paths in a family and tested, because the study's own sampler is too slow for rare rules. Donors still come from the study's sampler, unselected.

**Withheld rules**

| Rank | Rule | Need among 1,500 test-seed stories |
|---:|---|---:|
| 9 | (daughter, uncle) gives brother | 106 |
| 25 | (mother, sister) gives aunt | 65 |
| 41 | (granddaughter, brother) gives grandson | 33 |
| 50, replaces 57 | (son, daughter) gives granddaughter | 27 |
| 33, reported separately | (son, grandfather) gives father | 61 |

Rank 57, (wife, grandson), **cannot be tested** here: 3 of 1,500 stories need it, because another bracketing almost always avoids it. The replacement is the nearest more frequent rank that at least 1.5% of stories need and LEARN01 did not withhold. Ranks 56 to 51 have 0.1% to 0.9%. Only structure was looked at, no reader output. (son, grandfather) was seen in LEARN01 and is in no verdict.

**Donors.** One natural stream for all five rules, nothing selected. It ends when at least 3 donors need each rule, or at 400. If fewer than two need some rule at 400, `make` stops. Rank 50 is then replaced by rank 47, (grandson, brother), in a new version of this file.

**Scored stories.** 20 that need each rule, 10 that need none, 30 traps (6 for each rule). A story can need two rules and then counts for both.

## Learning

For each reader and each rule, the background is the table of 64 word rules minus that rule.

1. Without looking at any answer, list for every donor what each single rule would make the graph answer. The graph asks a donor only if it has no answer, no conflict, and at least one single rule would complete the derivation.
2. Take these donors in stream order. The checker says who c is to a, from the generator's tree. It knows donors only.
3. Keep each hypothesis that gives exactly the checked answer. Drop each hypothesis that gives another answer on any checked donor.
4. The rules that explain the largest number of checked donors survive. **Admit** when exactly one survives, it explains at least two donors, and at least a third of all donors checked so far.
5. Stop at the first admission or after 12 checked answers. Nothing is revised later.

**Reading errors, decided beforehand**
- A misread donor often has no hypothesis for its checked answer. It counts as an answer spent and does not empty the set. This is why step 4 counts agreement and does not take the plain intersection. Without reading errors both are the same. The plain intersection is reported as `strict`.
- A misread donor can make the right rule predict a wrong answer. The right rule is then dropped for good, and the result is "nothing learned".
- Two misread donors can agree on a wrong rule. It is admitted, used and counted as a wrong admission.

The one-third line was set on test seeds with simulated reading errors. In that simulation it cut wrong admissions under permuted answers by about half and had a price: with 7% misread stories, right admissions of the rarest rule fell from 89% to 71%, and the other rules did not change.

## Arms, never added together

| Arm | What changes |
|---|---|
| `two` (primary) | Two agreeing donors |
| `one` | One donor is enough |
| `strict_two`, `strict_one` | Plain intersection |
| `permuted_two`, `permuted_one` | Answers permuted over the whole donor stream |
| `question`, `frequency` | LEARN01's two ways to ask about a pair, same donors, same budget, stop at the first answer |
| `told` | The harness names the rule. Reading without learning |
| `none` | No learning |

Each is run with gold relations as the ceiling and with the 20 checkpoints.

- **Why the permutation covers the whole stream.** Donors that need (mother, sister) always have the answer "aunt". Shuffling answers among them changes nothing.
- **Plain table.** `learn.py` works on a plain list. `journal.py` repeats the primary arm for the served reader with the application's journal: relations stored and confirmed as records, checked answers stored, rule taught, asked and withdrawn by the application. The two are expected to tie. **A tie means** that elimination and accuracy come from the procedure and the solver, and that the journal adds provenance, storage and withdrawal but no accuracy. A difference is a defect, not a finding. The journal holds part of the scored stories, to save time.

## Decision rules

A right rule gives the right answer only if the story is read correctly. An answer where no answer exists is wrong. A conflict counts as abstaining.

**1. Identification** (served checkpoint, arm `two`, registered order, four rules; a rule not learned counts as no gain)
- **Supported:** at least 75% of the needing decisions gained, at least 3 of 4 rules at 60%, at most 1% of all scored decisions lost, at most 5% newly wrong.
- **Not supported:** below 40%, or no more gains than losses. **Partial:** anything else.
- **Condition:** over 200 permutations and the four rules, the served checkpoint admits a rule in at most 15% of cases. Above that, no identification claim is made. The single draws are reported and decide nothing.
- A wrong admission in the gold arm is a failure of the procedure, whatever the other numbers say.

**Why not one draw.** The first draft asked one permuted draw to admit nothing. On the full stub panel with gold relations, 200 permutations admitted something in 9%, 8%, 9% and 14% of cases (mean 10%), so one draw for four rules fails a sound procedure in about one of three cases. It did fail there. The condition was changed on 27 December 2026, before any reader saw a story of this test.

**2. Harm** (reported whatever verdict 1 says)
- **Primary count:** wrong rules admitted, in the registered order and as a share of 200 orders.
- **Traps:** stories whose two people have no relation word in the tree, so any answer is wrong. Each is chosen because a rule that explains some needing donor as well as the right one would answer it. The full table is silent on it.
- **Generator's trees:** each admitted rule is compared with every matching pair of steps in 60 families, and its effect is counted on up to 3,000 chains with gold relations. The graph never sees this. The right rule is shown beside it, because it is not always true either: a son's grandfather is as often a father-in-law.
- The 5% line of verdict 1 can miss a wrong rule, because the traps of one rule are fewer than 5% of the scored decisions. That is why this verdict is separate.

**3. Edges** (arm `two`; averaged over 200 donor orders, so that the luck of one order does not decide)
- **Outcome:** for each needing decision, the share of orders after which it is gained. Stories count equally within a rule, rules count equally.
- **Unit of the test:** one trained checkpoint. An exact permutation test compares the four values of one arm with the four of the other, two-sided. Decisions and stories are never treated as independent.
- **Better:** p below 0.05. With four against four this happens only when every checkpoint of one arm is above every checkpoint of the other (p = 2/70 = 0.029). Pairing seeds would allow no p below 0.125.
- The interval draws seeds and stories again, in pairs. With four seeds it is too narrow and is descriptive. The rules and the donor stream are fixed, so nothing here extends to other rules.
- `told` shows how much of a difference is reading of the scored stories. The rest is learning.

**Smallest difference that can be detected.** For 80% power, the difference must be about 2.0 times the seed spread of the weaker arm if the stronger arm spreads a third as much, and 2.9 times if both spread alike. With a spread of 0.05 (`ergt_identity_noedge` in `t3`) that is 0.10 to 0.15. With 0.10 it is 0.20 to 0.29. The gap in `t3` is 0.09 before learning adds to it. Smaller true differences will probably show as "no difference shown", which is not evidence that the readers are equal.

## What each result would and would not support

| Result | Supports | Does not support |
|---|---|---|
| Identification supported | Two checked answers to stories' own questions were enough to find a withheld rule on these stories, with ERGT's readings | Discovery of an unknown rule: the rule was withheld from a table that contains it. Learning in ERGT: its weights do not change |
| Gold arm complete, served reader partial | Reading errors limit elimination | A defect in the procedure |
| `one` equal to `two` | A second donor was not needed here | One donor is enough elsewhere |
| Elimination better than `question` | The change of question helped on new rules | A general way to ask questions |
| Edges better | The edge weights help this pipeline, each arm at its tuned setting | That geometry beats attention, or any effect outside kinship stories |
| Journal equal | See above | An accuracy gain from the graph |

## Limits known beforehand

- Exactly one rule is missing, and the vocabulary and the other 63 rules are correct. Elimination would be much weaker with several missing rules.
- The checker is perfect. It is the generator's own tree.
- Four relations, one domain, marked names, given genders, four rules. The rules are not independent draws.
- The admission rule was designed by looking at simulated donors for these same rules on other seeds.
- 200 orders share one donor stream. They remove the luck of the order, not of the stream.

## Added on 27 December 2026, before the freeze

The owner's brief for LEARN02 authorised this run with a limit of 90 minutes for everything, retries included. The trace of LEARN01's failed rule from its stored records is in `../learn02b/design/DIAGNOSTIC-LEARN01.md`: the readings were right and the right rule was a candidate every time. The question rule preferred pairs with many possible results without asking whether the checker can answer, and the first answer was admitted without a test. On those seen donors the elimination of this file finds the rule after five answers. That is a diagnosis, not evidence for this test. Choosing between questions is a separate test, LEARN02-B.

## Time and the agreed cut

Measured on stub stories: 0.02 to 0.09 s per story and checkpoint, so all five readers stay.


Reading takes (donors + 140) times 20 single-story passes, about 7,000 when the stream has 200 donors. `read.py smoke` measures the seconds per story. If their mean over the five readers predicts more than 60 minutes, remove `ergt` and `arm_a_s3` from `READERS` in `common.py` **before the freeze**. That saves 40% of the passes. It costs three secondary comparisons and leaves the primary one and `arm_b`. Fewer seeds is not an option: with three against three the test can never go below 0.05.
