# Fields of Brain 01.3

27 December 2026. 400 new stories (200 with 4, 200 with 8 relations), one reading each. Arms H, W, T, Mix, T2, D, S, P at 0, 10 and 25 checks per 200 stories; checker error 0 (one run), 5 % and 10 % (ten replicas); correlated second checker for T2 and D at 5 %. 416 locked logs.

Aliases: `st` story, `cl` claim, `L` label, `T` label type, `p` person position, `rec`, `fam`, `pat`, `ch`, `fp` opaque ids. Label structure: `../VOCABULARY.json`. Row files are gzip JSON lines. Numbers, true, false and null are as in the source.

## Files

| File | Rows | Content |
|---|---:|---|
| stories.jsonl.gz | 400 | the 400 stories without their text |
| readings.jsonl.gz | 400 | one reading per story: links, margins, full logits |
| claims.jsonl.gz | 3776 | RETROSPECTIVE identity table: links behind each claim id |
| tiers.jsonl.gz | 3776 | tier and proof membership of every claim |
| orders.jsonl.gz | 11328 | the fixed orders H, T, W of every claim |
| lists-summary.json |  | pool counts, tier moves by the fill, seconds, original digest |
| replies.jsonl.gz | 9654 | every locked question and reply of every arm, rate and replica |
| lock.json |  | lock digests, seconds per arm, list of 416 conditions |
| scores.json |  | CORRECTED scoring (hidden questions re-indexed); this is the valid result |
| scores-FIRST-WRONG-misindexed.json |  | FIRST scoring, WRONG for Q2 and Q3; kept as a record |
| true-relations.jsonl.gz | 400 | true links of every story; order [from, label, to] |
| hidden-questions.jsonl.gz | 400 | CORRECTED positions of Q2 and Q3, answers of Q1, Q2, Q3 |
| hidden-questions-FIRST-WRONG-misindexed.jsonl.gz | 400 | frozen file whose Q2 and Q3 positions follow another order of people; answers identical |
| extra.json |  | post hoc, exploratory arm TW, totals |
| made.json |  | how the stories were made |
| prior.json |  | prior of arm D |
| frozen.json |  | hashes frozen before the run |
| metrics.json |  | metrics of the first return |
| recount-summary.json |  | summary of the internal recount |
| steps.jsonl.gz | 17 | every numerical step in order with wall and processor seconds; failed steps are marked |
| logs.json |  | printed output of the steps, one list of lines per log |
| PLAN-13.md |  | document, paths and relation words replaced |
| NOTE.md |  | document, paths and relation words replaced |

## Fields in the row files

| Field | Meaning |
|---|---|
| `answers` | true answers of Q1, Q2, Q3; in LEARN files the number of checked answers used, or the decisions per target [status, label] |
| `applied` | reply that entered the state: true, false, or null for none |
| `arm` | policy name, see the plan |
| `charge` | cost of the check in the loop arms |
| `claim` | claim alias: one link or a link with its exact inverse |
| `cpu` | processor seconds; null where not measured |
| `edges` | links. In readings [from, to, label]; in true-relation and LEARN files [from, label, to] |
| `end` | budget spent after this item |
| `error_rate` | simulated checker error |
| `failed` | true for a step that ended with an error |
| `gender` | gender of the synthetic person, needed for the inverse label |
| `group` | in 01.2T and 01.3: links of the claim [from, to, label] (01.3 only for proposals); in LEARN studies: role of the story (donor, scored, need, noneed, reverse, trap, scope) |
| `id` | story alias (kept field name of the source) |
| `in_proof` | the claim lies in a minimum proof of the current or tied answers |
| `k` | number of relations stated in the story |
| `lengths` | path lengths of Q1, Q2, Q3 on the true graph |
| `links` | claims: [from, to, label]; bank: links [from, label, to] |
| `logits` | [from][to][20 label scores]; column order in ../VOCABULARY.json, the no-relation column was not stored |
| `margins` | one per link, same order: score of the emitted label minus the best other label |
| `order` | name of the fixed list, arm/stratum |
| `outcome` | provisional, corroborated, pending, dependent or conflict |
| `people` | people of the story in stored order |
| `person` | p0, p1, ...; an integer i in a link means person p<i> |
| `proposal` | suggested answer |
| `queries` | [from, to] positions of Q2 and Q3 |
| `question` | [head, tail] of the story's own question (Q1) |
| `rank` | position in the fixed list from 1; in replies the tier at the time of asking, 0.5 for a proposal; null where the arm has none |
| `relations` | number of relations in the stories of this stratum (01.2T, 01.3); in LEARN02-B the true or menu links [from, label, to] |
| `replica` | replica number of the simulated errors |
| `reply` | first reply of the simulated checker |
| `route` | which list the item came from |
| `same_bits` | a second identical pass gave bit-equal scores |
| `second` | second reply, only when bought |
| `seconds` | wall seconds |
| `start` | first unit of budget of this item |
| `status` | readings: [answer label or null, solver status]; elsewhere the status of a decision or request |
| `step` | position in the log from 1 |
| `story` | story alias, one per story content in all studies |
| `tier` | 2: in the proof and a NO changes the answer; 1: no answer now and a reply gives one; 0: neither |
| `uid` | claim alias (kept field name of the source) |
| `value` | the source record of this story, claim or pair, unchanged apart from aliases |
| `what` | name of the step |

Keys that are aliases or numbers (stories, claims, people, labels, budgets) are not listed. In the whole JSON files the keys are those of the source: totals per arm, budget and stratum. Their rules are in the plan and result documents of this folder.
