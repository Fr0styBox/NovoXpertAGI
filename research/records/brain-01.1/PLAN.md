# Brain 01 implementation plan (private, local, frozen before scoring)

Planner output, 27 Dec 2026. Binding brief: `kit/00..03`, `kit/reference/*`. Baselines: app `research-merge@dbd1dd0`,
engine `09379dc`, served checkpoint NT3 `ergt_identity` seed 21101 (`sha256 a94606f4...50bc`), reader `StencilAnchorReader`.
Rules for every package: English only; no network, installs, training, push; never write outside `<WORK>\brain01`;
never print story text; interpreter `<PYTHON> -B`, `torch.set_num_threads(2)`.

## 0. Facts confirmed from code and probes (development information, non-scored seeds 990001/990002)

| Suspicion | Finding |
|---|---|
| 2. identity kernel | Confirmed. `KernelSubstrate._mixing_kernel` returns the diagonal, so `psi` never reads `edge_memory`; `psi` is bit-identical under `random_geometry`. A final-step edit changes `world_edge_weight` and the derived `world_sparse_weight`, `world_edge_length`, `world_cone`, `world_action`, `world_program_mask` and post-loop summaries. The NT3 reader consumes only `psi` and `world_edge_weight` (`model.py` ERGTText.forward), so the others do not matter here. They would matter for kernel `geometry` (last-step transport feeds `psi`): the candidate refuses any kernel other than `identity`. |
| OPTIMIZED path | `profiles.resolve` maps every non-REFERENCE request on `kinship_text` to REFERENCE (`no_closure_on_nt3_path`). Nothing is re-routed on NT3. |
| 1. is 0.20 too weak? | Refuted as stated, confirmed in effect. One cell moved 0.20 log-odds shifts an entity pointer margin by 2.8 log-prob (median, max 7.6); 32 adversarially signed cells shift it 12.5 (max 24). Margins: median 71, 5th percentile 23. Adversarial signs exceed the margin in 1.1% of 820 event-roles and changed 2 answers. The registered rule (toward earlier verified weights) is not adversarial: with 20 to 100 donors it changed 1,829 to 5,112 cells in 76 to 134 later stories (median step 0.07, 30% clamped at 0.20) and changed **0 relations and 0 answers in 300 later stories**; all 8 reader errors stayed. |
| matching | Two natural donors give **zero** matching keys (two roots needed), also with a 2-template pool. 20 donors expose 56% of later stories, 100 donors 96%. Only 52% of emitted anchors sit on a kinship word; 48% sit on another non-name token within 3 tokens of one. Anchor candidates are therefore the stencil window, not the word alone. |
| 3. panel | Approved, section 6. It is frozen in the same manifest as the brief's sequence, before any scored reading, and is the C-vs-D measurement of the one demonstration, not a second benchmark. Owner may veto; then verdict 4 is reported on the sequence only. |
| 4. World.promote | Confirmed: one evidence key, one-way. No schema change is needed; section 3. |

Worktrees: `git worktree add` writes into the source repository's `.git`, which is forbidden for `research-merge`,
`ERGT-Core-clean` and the pinned library. Use `git clone --no-hardlinks <src> <dst>`, `git remote remove origin`, new branch.
The reader program checks that its library is at the configured commit and clean, so the engine candidate must be committed locally.

## 1. Engine candidate (package E): `<WORK>\brain01\engine` (clone of `ergt-library-09379dc`, branch `brain01/experience-hook`) and `<WORK>\brain01\home`

No existing engine file is edited. Two new files only.

`src/ergt/nt3/experience.py`
- `CONTRACT = "brain01.geometry/1"`, `BOUND = 0.20`, `WINDOW = 3`, `REACH = 8`, `NEAREST = 4`, `MAX_SITES = 512`.
- `sites(tokens, mention_positions) -> list[(anchor, mention, pattern_id)]`. Observable inputs only. Candidates: every
  non-name token within `WINDOW` tokens of a single-token kinship word (`kinship.WORDS` without a hyphen), same sentence
  not required. For each, the `NEAREST` mentions with `0 < |offset| <= REACH`, ordered by (`|offset|`, offset).
  `pattern_id = sha256(canonical([CONTRACT, left3, token, right3, offset]))[:32]` with names masked as `X`, text start and end
  padded. Order by (anchor, |offset|, offset), truncate at `MAX_SITES` and report `truncated`.
- `shift(w, supports, bound)`: the reference function, unchanged semantics (two or more roots, concordant sign, clamp, untouched 0 and 1).
- `Request(mode, scope, bound, view)`, frozen dataclass built by `parse(raw)`; `view` maps `(pattern_id, world, direction)` to
  a tuple of `(root, weight)`. `parse` raises `ValueError` on any unknown key, `bound` outside `(0, 0.20]`, more than 200,000
  keys, non-finite weight, repeated root, direction outside `anchor_to_mention | mention_to_anchor`.
- `_experience_forward`: compiled once from `inspect.getsource(physics_core.PhysicsNativeSubstrate.forward)` in
  `vars(physics_core)`, exactly as `runtime._patched_forward`, with four replacements, each asserted to occur once:
  the kernel statement (same text as `runtime._PATCHED_STATEMENT`); `observe_spectrum: bool = False,` gains a following
  `experience=None,`; `for _ in range(self.config.field_steps):` becomes `for _step in ...`; and before
  `edge_memory = edge_memory * obs["off_diagonal"][:, None].to(psi.dtype)` the two lines
  `if experience is not None and _step + 1 == self.config.field_steps:` / `edge_memory = experience(edge_memory, valid_token_mask)`.
  `experience` is a request-local closure. It is called as `_experience_forward(model.substrate, ...)`; the model object,
  its class and every module global stay untouched. Off mode never reaches this function.
- `_traced_reader_forward`: same technique on `AnchorReader.forward`, replacing `return logits, where // self.slots` by a
  return that also carries `pointer` (log-softmax, `[B,T,M,slots,2]`), `relation` and `where`.
- `apply_final(edge_memory, valid, cells, view, scope) -> (tensor, changes)`: torch port of the reference. Requires
  `torch.is_inference_mode_enabled()`, batch 1, square, kernel `identity`; clones once; skips `i == j`, invalid positions,
  weights at 0 or 1, keys absent from `view`, opposed supports; raises on a repeated cell or a saturated result.
- `read(reader: NT3Reader, text, genders, query, story_id, raw_request) -> (record, trace)`. Builds a shadow
  `NT3Reader(proxy, reader.vocabulary, reader.rules, ...)` whose `proxy(batch)` runs the reference forward and, in mode
  `apply`, the experience forward, then `_traced_reader_forward`; the unmodified `NT3Reader.read` builds the record.
  Mode `observe`: reference geometry only, record byte-identical to off. Any `ValueError`: log to stderr, return the
  reference record and `trace = {"status": "rejected", "reason": ...}`.

Trace (JSON, bounded, no tokens):
```
{"contract","mode","status":"applied|observed|rejected","scope","bound","kernel","psi_identical":bool,
 "files":{"experience.py":sha,"physics_core.py":sha,"model.py":sha},"sites":N,"truncated":bool,
 "site_list":[[anchor,mention,pattern_id],...],                 # at most MAX_SITES
 "cells_changed":N,"cells":[[world,row,col,before,after,pattern_id,direction,[roots]],...],   # first 2000, plus "cells_digest"
 "bindings":[{"event":id,"anchor":t,"slot":s,"source_mention":p,"target_mention":p,
              "source_top2":[[entity,logp],[entity,logp]],"target_top2":[...],
              "weights":{"source":[[8 a2m],[8 m2a]],"target":[[8],[8]]},"on_site":bool}],
 "reference":{"relations":[[head,relation,tail,anchor]],"answer","status"},          # mode apply only
 "first_difference":null|"pointer_scores"|"endpoint"|"relation_set"|"decision","max_pointer_shift":float}
```
`tests/check_experience.py` (no pytest dependency, runs with `-B`): the 12 reference tests ported to tensors; compiled
source has the four patches; `observe` and empty-view `apply` give records and `world_edge_weight` bit-identical to
`NT3Reader.read`; a view with one key changes exactly the listed cells and no other tensor value; `psi` identical; kernel
`geometry` refused; repeated root, future bound, NaN rejected with the reference record returned.

`home/ergt_reader.py`: copy of `ergt-home-v3/ergt_reader.py` plus one branch. If `task == "kinship_text"` and
`context` has key `experience`: `profiles.read(shadow_reader, ...)` through `experience.read`, and `reader["geometry"] = trace`.
Without the key the original lines run unchanged. `home/config.json`: `library = <WORK>/brain01/engine`, `commit` = candidate
commit, same `profile`, `ergt_home`, checkpoints and digests. Reader version becomes `ergt-nt3/<candidate12>/a94606f4a7cf`.
Parity receipt `home/PARITY.json`: 200 non-scored stories in process (records identical to the pinned library) and 5
through both homes with `--record` (stdout identical except the commit in `reader.version`). Flag state: off unless a request carries `context.experience`.

## 2. App side (package A): `<WORK>\brain01\app` (clone of `research-merge@dbd1dd0`, branch `brain01/world-model`)

All records use the existing table and KINDS. New schemas are payload names only. Existing tests must stay green
(`python -B scripts/check.py`). Every default keeps today's behaviour.

| File | Change |
|---|---|
| `core/orchestration/reader.py` | `ReadResult.geometry: dict | None = None`; `parse_geometry(raw)` (contract string, bounded lists, ints, finite floats, 32-hex ids); `check_response` reads `reader.get("geometry")`, malformed gives `unavailable/malformed_geometry`. |
| `core/orchestration/world.py` | One read-only method `rows(owner, scope=None) -> list[dict]`: live rows as in `project` plus `generation`, `provenance`, `lineage`. `project` and digests unchanged. |
| `core/orchestration/support.py` (new) | Roots, checks, tombstones, standing, derivations. Below. |
| `core/orchestration/experience.py` (new) | `observations_from(result.geometry, confirmed)`, `materialize(world, owner, scope, episode) -> view`, `request(view, scope, mode) -> dict` for `context["experience"]`, `oracle(rows, ...)` = vendored reference `materialize` for the rebuild test. |
| `core/orchestration/policy.py` (new) | Diagnosis and action choice, section 4. Pure function of an allowlisted snapshot. |
| `core/orchestration/composition.py` | `Answer.supports: tuple[tuple[str, ...], ...] = ()` (every distinct complete support set, at most 8); `rules(..., usable=None)` optional predicate. |
| `adapters/readers/world_bridge.py` | `store_reading(..., episode=None)`: when `result.geometry` is present, one extra `observation` record `novoxpert.geometry-trace/1` (store = reader store, record = digest(source, scope, mode, view digest)) holding the trace. `relations(..., usable=None)`. |
| `adapters/teachers/simulated.py` (new) | `SimulatedTeacher(path)` and `LocalChecker(path)`: two classes, two sealed files, no shared state. Both idempotent by `request_id`. |
| `applications/cli/v3.py` | `read --experience off|observe|apply --episode ID` (default off; `READ_CONTEXT` gains `experience`, filled by the CLI from the world, never by the user); ops `next`, `act`, `resume`, `trail`, `rebuild`; `withdraw --root ROOT`. |

Records (store, schema, kind; identity as today):

| Concept | Record |
|---|---|
| Episode | `observation`, store `episode`, schema `novoxpert.episode/1`, record = episode id. Payload: scope, permission, reader version, fingerprint, engine and contract revisions, `commit` = `World.generation` at admission, region digest. |
| Proposal | Existing `prediction` records, untouched, plus the geometry-trace record (anchor, role mentions, world, positions, raw weights, reading version). |
| Check (support) | `observation`, store `verifier:<checker>`, schema `novoxpert.check/1`, record = digest(claim key, root). Payload: `claim`, `root`, `source_type`, `episode`, `verdict` bool, `scope`. One record per (claim, root): a repeated root is `already_seen`. Verdict true on a proposed claim calls `World.promote(claim, check)`. A teacher answer is a `lesson` in state `proposed` with `root = teacher:<request_id>`; a check whose root starts with `teacher:` is refused. |
| Pattern observation | `observation`, store `pattern:<reader version>`, schema `novoxpert.pattern-observation/1`, record = digest(episode, pattern, world, direction). Payload: `episode`, `root` (root of the check that confirmed the binding), `pattern`, `world`, `direction`, `weight`, `relation` key, `check` key, `mode` (must be `observe`), `derived_from_prior` (true when the episode ran in `apply`). Promoted with the check as evidence. |
| Tombstone | `objection`, store `tombstone`, schema `novoxpert.root-tombstone/1`, record = digest(root). `withdraw --root` admits it, then calls `World.withdraw` on every live record whose payload root equals it. Floors make a replay return `withdrawn`. |
| Derivation | `decision`, store `derivation`, schema `novoxpert.query-decision/1`, record = digest(episode, question). Payload: status, relation, `supports` (alternative complete sets of record keys), `surviving`, snapshot generation. |
| Action | `decision`, store `action`, schema `novoxpert.action/1`, record = `request_id` = digest(episode, state digest, dependency). Revision 1 `pending` (dependency, diagnosis, alternatives with cost and predicted outcomes, chosen, reason, executor, budget, state version) is committed before dispatch. Revision 2 is the receipt. Executor receipts are records in store `executor:<name>`, record = `request_id`. |

`support.py` interface: `add_check(world, owner, scope, claim, root, source_type, verdict, episode, checker)`;
`standing(world, owner, scope) -> {claim key: {"roots": [...], "refuted": bool}}` rebuilt from rows (live true checks minus
tombstoned roots; any live false check sets `refuted`); `usable(standing, need)` with `need = 1` inside the episode that
produced the check and `need = 2` for a cross-episode prior (learned rules, pattern keys); base-table rules are initial
knowledge and exempt; `withdraw_root(world, owner, scope, root, by) -> affected claim keys`;
`refresh(world, owner, scope, affected)` recomputes only derivations whose support sets meet an affected key and writes
revision + 1; `rebuild(world, owner, scope)` recomputes all into a fresh in-memory world; `verify` compares both digests and,
on a difference, adopts the rebuild and logs `local_update_unjustified`.
`materialize` excludes: other scope, current episode, tombstoned root, `mode != observe`, `derived_from_prior`, refuted or
disputed claim, a root with two different weights for one key, keys with fewer than two roots.
`resume`: for each action whose latest revision is `pending`, look up `executor:<name>/<request_id>`; adopt it, or
re-dispatch a local idempotent executor; anything else stays `pending` and is listed with the exact command.

## 3. Decision rule (identical in every arm)

Decision for (episode, question) = `composition.answer` over the episode's own reader relations plus usable composition
rules. `correct` = answered and equal to the sealed target; `wrong` = answered otherwise; `abstained` = missing or conflict.
Reader relations are used as read (state `proposed`); only rules and pattern keys carry cross-episode support.
The pattern records have one downstream use, the same function in B, C and D: `policy.flags` marks an emitted relation
`atypical` when its site matches a usable key and the mean absolute log-odds gap to the supports exceeds 0.20. Flags order
checks; they never change a decision. Geometry is the only difference between C and D.

## 4. Graph-directed action policy (hand-designed; reported as such)

Input allowlist: relations of the episode (head, relation, tail, state, flags), rule states with root counts, the question,
remaining budgets, the fixed menu, the declared inverse table. No gold, targets, checker or teacher files, ids that encode answers.

| Diagnosis of the first unresolved dependency | Trigger |
|---|---|
| `broken_path` | no path from start to goal within `MAX_HOPS` |
| `missing_composition` | a path exists and a needed rule is absent, proposed, refuted or below the needed roots |
| `questionable_role` | reverse relation absent or of a type that the declared inverse table excludes, or flag `atypical` |
| `unsupported_relation` | an emitted relation on the path that a negative check or dispute touches |
| `contradiction` | two different answers, or a refuted claim on the only path |

Menu (teacher cost, verification cost): `consistency_check` (0, 0) local recomputation of the inverse table;
`witness_check(claim)` (0, 1) the checker confirms or refutes one named claim against an independent record, or says
`no_record`; `path_gap_check(pair)` (0, 1); `ask_teacher(rule pair)` (1, 0) creates a proposal only; `stop`.
Choice: for every retained alternative path take its first unresolved dependency and list the applicable menu entries.
Drop an entry when no possible outcome changes the answer, its admissibility or an abstention (hypothetical evaluation as
in `composition.question`). Sort by (teacher cost, verification cost, minus the number of alternative paths the outcome can
settle, entry name, dependency) and take the first that fits the budget. Persist menu, dropped entries with reasons, the
choice and the sort key before dispatch.
STOP: answered with usable support (`sufficient`); no entry survives or the checker said `no_record` (`irreducible`);
budget spent: one teacher question per episode, three verifications per episode, twelve per arm (`exhausted`); four actions
per episode; any refused or unknown receipt (`pending`). `--budget 0` lists the choice and dispatches nothing.

## 5. Frozen demonstration sequence (package H: `<WORK>\brain01\run`, sealed data in `<WORK>\brain01\sealed`)

`prepare.py make` builds everything from the NT3 generator (test template pool, `kind` as stated, k = 4) with new seeds
`7301xxxx` (none used by NT3, LEARN01/02 or the probes). Selection reads visible text and the generator's family only,
never a reader. Scope `kinship_text/brain01-v1`. Base knowledge in every arm: the 64 word rules minus three withheld pairs
R1, R2, R3 (LEARN02 ranks 9, 25, 41), admitted as supported lessons from origin `training-table`.

| # | Episode | Built so that | Expected role |
|---|---|---|---|
| E1 | donor 1 | family F1, needs R1, contains sentence template T (first template by seed that the generator can place in all of E1, E2, E3, Q1, Q2) | teacher asked for R1, checker root `family:E1` |
| E2 | donor 2 | family F2, other directed chain, needs R1, contains T | action differs from E1: witness check, root `family:E2`; R1 and T keys reach two roots |
| E3 | third source | family F3, contains T, needs no withheld rule | third root for T keys |
| Q1 | supported | new family, needs R1, contains T | rule reuse; exposure in D |
| Q2 | multiple bindings | contains T with three or more mentions within 8 tokens of its kinship word | exposure with rival sites |
| Q3 | nothing to learn | no withheld rule, no T | zero exposure, no action |
| Q4 | unresolved gap | `unanswerable` kind | path-gap check, justified abstention |
| Q5 | unrelated scope | as Q1 but read under `kinship_text/other-v1` | zero exposure, no reuse, D equals reference |
| Q6 | two gaps | needs R1 and R2 | one teacher question (R2), bank witness, answer |
| Q7 | wrong teacher | needs R3; sealed teacher answer is wrong | checker refutes, stays provisional, abstain |
| Q8 | new wording | needs R1, no template shared with E1 to E3 | zero exposure, rule reuse |

Sealed files, one reader each: `teacher.json` (rule answers, R3 wrong), `checker.json` (family records of E1 to E3 over
chain persons, and a bank of other families for rule witnesses; no later answer), `targets.json` (scorer only).
CLI script `demo.cmd`, arm D: read E1 (`observe`), `next`, `act`, confirm the checked bindings, read E2, `next` (control:
the same call on a copy of the world without E1 must choose `ask_teacher`), `act`, read E3, **new process**, `status` and
state digest equal, Q1 to Q8 with `--experience apply`, `trail --question` for Q1, `withdraw --root family:E1` (R1 and T keep
roots E2 or E3: Q1 unchanged), `withdraw --root family:E2` (R1 falls below two roots: Q1 abstains; T keys keep E3 only: D
equals reference), `rebuild --verify`.

Arms. Same checkpoint, text, base table, sealed teacher and checker, budgets. The world after E3 is one file; C and D start from byte copies of it.

| Arm | History | Reading mode | Downstream |
|---|---|---|---|
| A | fresh world per episode (base table only) | off | decision rule; policy with empty history |
| B | flat table file: verified rules with root counts and pattern records, same eligibility function; no lineage, no derivations; fixed order (teacher, then check) | observe | decision rule, `policy.flags` |
| C | world graph | observe | decision rule, policy, `policy.flags` |
| D | byte copy of C's snapshot | apply, view = `materialize` at the pre-episode snapshot | exactly as C |

Pass 1 (primary): every later query read once, assistance disabled, decision recorded. Pass 2 (cost): actions allowed,
histories isolated, startup acquisition (E1 to E3) and retries charged to B, C and D. A and B may reuse a cached reader
response only for a byte-identical request; cache hits are logged.

## 6. Paired exposure panel (C versus D only, same freeze)

- Stream: natural test pool, `distractors`, lengths 4, 8, 10 in equal parts, seed `73010002`; wording not shared with any
  NT3 file, LEARN01/02, the probes or the sequence (LEARN02 `masked` check). First 60 stories are donors, next 600 are scored. Nothing is dropped after generation.
- Donors are read in `observe`; a binding is checked against the generator's family record (root `family:<story>`);
  pattern observations are stored as in section 2. The view digest is frozen in `FROZEN-2.json` before any scored story is read.
- Each scored story: C = `observe`, D = `apply` with the frozen view, D' = `apply` with the matched irrelevant view (the same
  keys with supports reassigned by a fixed derangement of pattern ids within world and direction, seed `73010003`). No
  actions, full 64-rule table, one decision each. Run in process through `experience.read`; 5 stories are also read through the CLI and must agree.
- Primary count: g = stories with C not correct and D correct; l = C correct and D not correct. Test: exact two-sided
  binomial on (g, l), alpha 0.05. Reported with it: all nine transitions, exposure (stories with a changed cell), changed
  cells, changed pointer argmax, changed relations, changed decisions, the same for D', zero-exposure stories.
- Every g case is replayed with its supporting keys removed and under D'. It counts as traced only if removal restores C's reading.

Verdicts (words from `03-RETURN.md`):

| Verdict | supported-on-this-panel | contradicted | inconclusive / blocked |
|---|---|---|---|
| 1 Implemented | `demo.cmd` completes on the real reader (provider `ergt`, checkpoint fingerprint, candidate version), including restart and withdrawal | a step needs a stub or manual repair | blocked: reader or parity unavailable |
| 2 Graph-directed action | E2 chooses differently with and without E1 in the snapshot, same menu, action record generation below the receipt's. Always labelled hand-designed | same action in both | blocked |
| 3 Geometric effect | at least one changed cell changes the pointer scores of an emitted binding, and all parity controls pass. The count of changed endpoints is stated in the same sentence; with none, the wording is "reaches pointer scores, no binding changed" | cells change and no pointer score does | inconclusive: zero exposure; blocked: parity fails |
| 4 Useful feedback | g > l with p < 0.05 and every counted g traced | at least 300 exposed stories and g = 0, or l > g with p < 0.05 | otherwise; one traced g is a mechanism demonstration only |
| 5 Reduced assistance | D uses fewer requests than both B and C in pass 2 at equal or higher correct count and coverage, no added wrong acceptance, controls intact | D's requests equal or exceed C's with the same readings | counts differ in both directions |

What persistent memory achieves without geometry (B and C against A) is reported in its own table and enters no verdict about D.

## 7. Leakage traps and blocks

| Trap | Block |
|---|---|
| Later answer used as prior | `materialize` drops the current episode; checker file holds no later answer; test asserts no later episode id in any view |
| Sites chosen from predictions | `sites()` takes tokens and mention positions only and runs before the forward; test: identical site list when the model is replaced by a random one |
| Winning anchor leaks through donor observations | donors contribute only in `observe`, only bindings with a true check; `derived_from_prior` rows excluded |
| Names or positions as identity | pattern id masks names and uses offsets; entity links never cross episodes |
| Same root counted twice (repeat, inverse, descendants) | one check record per (claim, root); inverse relations of an episode share its root; test |
| Teacher verifies itself | roots starting `teacher:` refused by `add_check`; teacher and checker are separate classes and files |
| Policy sees labels or checkpoint rules | allowlisted snapshot; `policy.py` imports nothing from adapters; planner runs as its own CLI process; the checkpoint's `type_rules` are used only by the engine's own `decision`, which no arm reads |
| Equivalent forms of a withheld rule stay in the table | `prepare` withholds per word pair and records which same-type pairs remain; reported, not hidden (LEARN02 finding goes in the return) |
| Tuning on scored data | two freezes with digests; scripts refuse to run when a frozen file or the manifest changed; probes used other seeds |
| Case selection by reader success | `prepare.py` imports no torch; panel takes the stream in order |
| Stale replay | floors per lineage plus root tombstones; test replays every withdrawn record |
| Arm contamination | one world file per arm; C and D snapshots compared by digest before pass 1 |
| Nonspecific sensitivity taken as benefit | D' and prior-removal replay |

## 8. Required controls mapped to tests

| Control (02-ACCEPTANCE) | Test |
|---|---|
| disabled, empty, revoked-only, wrong-scope equal the reference | E `check_experience.py` and H `controls.py`: bindings in order, `score_margin` floats, relation set, anchors, decision compared field by field on E1 to Q8; any difference stops promotion |
| nondeterminism | each control read twice; differences disclosed |
| restart recovers state | A `tests/unit/test_brain_restart.py`; demo digest before and after the new process |
| repeated root once; revoked replay; alternative support kept; update equals rebuild | A `test_support.py` (ported reference tests 4, 7, 8 plus derivations), `rebuild --verify` in the demo |
| novel unsupported relation stays provisional; wrong teacher; correct answer approves no edge; zero budget | A `test_policy.py`, demo Q7, `next --budget 0` |
| action persisted before dispatch, no double charge | A `test_actions.py` with the `_before_commit` fault hook and a killed dispatch |
| cells, pointer scores, endpoints, facts, action, decision logged; first differing stage | trace fields of section 1 stored by `store_reading`; H `score.py` reports `first_difference` per story |
| remove the prior and replay; irrelevant perturbation | section 6 |
| stop on leak, stale replay, unauthorized action, wrong disabled path, new harmful acceptance | H `run.py` aborts scoring, keeps all records, finishes independent safe work |

## 9. Packages, writers, order

| Package | Checkout (single writer) | Depends on | Deliver |
|---|---|---|---|
| E engine and home | `brain01\engine`, `brain01\home` | this plan | commit hash, `PARITY.json`, test log |
| A app | `brain01\app` | JSON shapes of sections 1 and 2 (fixture responses in tests, provider `fixture`, never in results) | branch, suite log |
| H harness | `brain01\run`, `brain01\sealed` | interfaces of E and A | `prepare.py`, `freeze.py`, `run.py`, `controls.py`, `score.py`, `demo.cmd`, `LEDGER.jsonl` |

Order: E, A and H `prepare.py` in parallel. Then integration on a stub sequence from seed `7309xxxx` (non-scored). Then
freeze 1 (design files, data manifest, engine and app commits, home config, contract constants). Donors. Freeze 2 (view
digests). Controls. Pass 1, panel, pass 2. Score once. No file under a freeze changes afterwards; a defect found later is
reported and the affected verdict is `blocked`.

## 10. Time budget (wall minutes of the one worker, two threads, charged in `LEDGER.jsonl`, hard stop 90)

| Item | Minutes |
|---|---|
| Already spent: planner probes | 5 |
| E tests and parity (200 in process, 10 CLI reads) | 6 |
| A suites (no reader) | 1 |
| Integration on the stub sequence (about 15 CLI reads at 20 s) | 5 |
| Demonstration: D 14 reads, C 8, controls 8, withdraw replays 4 | 12 |
| Panel: 60 donors, 600 x 3 readings, 5 CLI agreement reads | 9 |
| Prior-removal replays, scoring | 2 |
| Reserve for retries | 15 |
| Planned total | 55 |

At 75 minutes only the demonstration and scoring continue. At 90 everything numerical stops and partial evidence is reported.

## 11. Stated beforehand: what we expect to be null

1. Panel: g = 0 and l = 0, no changed relation, no changed decision; verdict 4 contradicted on this panel. Changed pointer scores, so verdict 3 with the wording "no binding changed".
2. D' changes about as many cells as D and also changes no decision.
3. Verdict 5: D's request count equals C's and B's. B, C and D need fewer teacher questions than A; that is ordinary persistent memory.
4. B and C give the same correct counts; the graph adds lineage, withdrawal and action reasons, not accuracy (as in LEARN02).
5. With two natural donors the pattern view is empty; exposure in the sequence exists only because template T is shared by construction.
6. Verdict 2 can be supported while the policy remains hand-designed. It shows nothing learned.
The first broken link, if these hold: verified earlier weights of a matching pattern differ from the current weight by a
median 0.04 log-odds, while a binding flips only when a margin of tens of log-prob is crossed. The recommended next change
would be a different rule, not a larger bound.
