# Brain 01.1 delta plan (replaces PLAN-v1 wherever they differ)

Scope: arms C, D, E and tests T1 to T5 of `kit11`. Dropped from PLAN-v1: arms A and B, the 11-episode sequence, the
600-story panel, D', the action policy beyond one conflict dependency, teacher and bank. Kept: clones not worktrees,
`experience.py` that recompiles `forward` (no existing engine file edited, default off, exact parity), `home` reader copy,
World rows only, one writer per checkout, no story text printed, `python.exe -B`, two threads.
Caps: 30 minutes for T1 to T5 and everything they need, shared with the 90 (5 used). Plan 25, reserve 5. Charged by wall
time in `run\LEDGER.jsonl`. The follow-up arm F (`NEXT-RULE.md`) runs only after T1 to T5 are scored, on its own data, from the rest of the 90.

## 0. The single key and what it implies (development facts, non-scored seeds, `probe\*.json`)

- Key = (scope `kinship_text/brain01.1-v1`, pattern P, world 0, `anchor_to_mention`). World and direction are declared from
  pointer sensitivity on non-scored stories (`probe3_errors.json`: world 0 carries about 16 of 29 units of summed gradient,
  world 4 about 8, worlds 1 and 6 none; the two directions are equal). P is chosen from text only, section 3.
- One key means one cell per matching site, so 1 cell (rarely 2) per story against about 37 in the PLAN-v1 probe.
- Honest expected size: donor-to-current gap is 0.04 log-odds at the median (5% above 0.5). E moves `0.2 * Q * tanh(gap)` with
  Q = 0.5 (two roots) or 0.6 (three): about 0.004 at the median, at most 0.12. Matched D moves `min(0.20, gap)`: about 0.04.
  A 0.20 move of one cell shifts a pointer margin by 2.8 log-prob (median), so E shifts it by about 0.06. Wrong or missing
  gold pairs have a pair-logit margin of 2.3 (median), correct ones 8.9. Expected: no changed binding in D or E, the gate
  finds no repair, U stays 0, E equals C. Many sites will also be vetoed as `no_consensus`. Stated before any scored run.

## 1. Engine package (builder 1): `brain01\engine` (clone of `ergt-library-09379dc`, branch `brain01/experience-hook`), `brain01\home`

New files only: `src/ergt/nt3/experience.py`, `src/ergt/nt3/_brain01/geometry_contract.py` and `guarded_geometry.py`
(byte copies of `kit11\parent\reference` and `kit11\src`; their sha256 are constants checked at import), `tests/check_experience.py`.
The two vendored modules are loaded with `importlib` under their own names (`guarded_geometry` imports `geometry_contract`
by that name); if a module of that name is already loaded from another file, refuse.

- `sites(tokens, mention_positions)`: as PLAN-v1 section 1 (stencil window 3, reach 8, nearest 4, `pattern_id`), contract `brain01.1/1`.
- `context["experience"]` (all fields required, unknown fields rejected):
  `{"contract","mode":"observe|D|E","scope","key":{"scope","pattern","world","direction"},`
  `"snapshot":{"revision","cutoff","donor_ids","revoked","conflict","events":[Evidence as JSON],"digest"},`
  `"ticket":null|{Ticket fields},"suspended":bool}`. `observe` needs only contract, mode, scope, key.
  The engine rebuilds the snapshot with the vendored `freeze(...)` and requires its digest to equal `snapshot.digest`.
- Hook: `_experience_forward` with the four source patches of PLAN-v1. The closure receives the raw final-step `edge_memory`
  before the off-diagonal mask, keeps a clone and its sha256, builds `Site(key, 0, anchor, mention)` for sites whose pattern equals `key.pattern`, then
  E: `FrozenRead(raw, valid, sites, scope=scope, active_worlds=range(n_worlds)).apply(snapshot, ticket, mode="E", suspended=suspended)`;
  D: parent `apply_final(raw, valid, sites, view, scope, enabled=True)` with `view = {key: ((root, raw_weight), ...)}` when
  `snapshot.status == "eligible"`, else an empty view (matched D: same donors, sites and eligibility; formula and 0.20 bound untouched);
  probe: `FrozenRead(...).apply(snapshot, mode="probe")`.
- Checked per request: inference mode, batch 1, CPU, kernel `identity`, edge features on, 8 worlds. Any `ValueError`:
  reference record returned, `trace.status = "rejected"`, reason logged to stderr (control failure).
- `read(reader, text, genders, query, story_id, raw_request, *, allow_probe=False) -> (record, trace)`.
  `capture(reader, text, genders, query, story_id) -> Capture` (raw tensor bytes and sha256, `valid`, `psi`, batch).
  `replay(reader, capture, raw_request, *, allow_probe=False) -> (record, trace)` verifies the sha256 and always starts from the raw bytes.
- Probe is unreachable from the CLI: `home/ergt_reader.py` accepts only `observe|D|E` and answers `invalid_request` to
  anything else; `allow_probe` exists only as a keyword of the in-process functions.
- Trace: PLAN-v1 trace plus `arm`, `raw_sha256`, `snapshot_digest`, `snapshot_status`, `q`, `u`, `ticket_valid`, `suspended`,
  per projected site `[world,row,col,before,after_cast,reason,gap,delta]`, and per binding `margin` (own minus best rival, both roles). No tokens.
- Labelled extra for arm F, in process only, same refusal by the reader program: `site_classes(tokens, mention_positions)`
  and `replay(..., {"mode":"F","deltas":[[world,row,col,delta],...]})`: adds `delta` in log-odds to raw cells, requires
  `|delta| <= 0.20`, skips 0, 1, the diagonal and invalid positions, refuses a repeated cell. Not used by T1 to T5.
- `tests/check_experience.py`: kit `test_contract.py` and `test_guarded.py` against the vendored copies; patches present;
  `observe`, E with an empty or ineligible snapshot, E without ticket, wrong scope: record and `world_edge_weight`
  bit-identical to `NT3Reader.read`; E and probe change only the listed cell; 1,000 replays identical; probe and F refused by the reader program.
- `home/config.json` pins the candidate commit; `home/PARITY.json`: 100 non-scored stories in process, 2 through both homes with `--record`.

## 2. App package (builder 2): `brain01\app` (clone of `research-merge@dbd1dd0`, branch `brain01/world-model`)

Existing suite stays green (`python -B scripts/check.py`); all defaults unchanged. Vendored copies of the two kit modules in
`core/orchestration/_brain01/`, hash-tested. `World.rows(owner, scope=None)` read-only addition. `ReadResult.geometry` and
`parse_geometry` as PLAN-v1. New module `core/orchestration/guard.py`; no policy module.

| Record | kind, store, schema, record id | Payload |
|---|---|---|
| Episode | observation, `episode`, `novoxpert.episode/1`, episode id | role (donor, calibration, sealed, fault), family group, chain digest, scope, reader version, region digest, `commit` = generation |
| Binding check | observation, `verifier:<checker>`, `novoxpert.check/1`, digest(claim, root) | claim key, root, receipt (digest of the checker's own record), verdict; role, direction, type and endpoints checked |
| Evidence | observation, `evidence:<reader version>`, `novoxpert.geometry-evidence/1`, digest(episode, key) | the `Evidence` fields: event, root, episode, commit, key, raw, receipt, independent, verified_binding, prior_derived |
| Snapshot | decision, `snapshot`, `novoxpert.snapshot/1`, snapshot digest | revision, cutoff, donor ids, revoked, conflict, entries, status |
| Calibration audit | observation, `calibration`, `novoxpert.calibration/1`, run id | locked reading digests, per-case counts, `synthetic` bool |
| Ticket | decision, `ticket`, `novoxpert.ticket/1`, snapshot digest | Ticket fields, audit record key, run id |
| Quarantine | objection, `quarantine`, `novoxpert.pattern-quarantine/1`, digest(key) | key, reason, audit key. No operation clears it |
| Tombstone | objection, `tombstone`, `novoxpert.root-tombstone/1`, digest(root) | root, by. Then `World.withdraw` on every live record with that root |
| Memory gate | decision, `memory-gate`, `novoxpert.memory-gate/1`, digest(episode, arm, key) | permitted bool, reasons, snapshot and ticket digests, generation; written before the reader starts |
| Dependency | decision, `action`, `novoxpert.action/1`, digest(key, cause) | `pending`, dependency `pattern_conflict` or `opposed_shift`, choice `local_check` or `stop`. One per cause |

Root resolution in `guard.root_of(episode)`: `family:<group>` from the episode record; a region digest already stored under
another episode id resolves to the first episode's root; inverses and descendants inherit; unknown is ineligible.
Evidence is written only from an `observe` trace (`prior_derived = False`), only for a binding with a true check whose
anchor and mention form a site of the key. An episode read in D or E yields `prior_derived = True`.
`guard.validate(world, owner, key) -> Gate`: rebuild the snapshot from live evidence, tombstones and conflicts (a false
check on a donor binding sets `conflict`); require a stored ticket for exactly that digest whose audit record is live and
not `synthetic` outside the scratch scope; quarantine or conflict sets `suspended`. Any mismatch fails closed: no ticket,
`suspended = True`. It runs before every read and before a ticket or dependency commit.
CLI (`v3.py`): `read --experience off|observe|D|E --episode ID --role R` (the CLI fills `context.experience` from
`guard.validate`; default off); `check-binding --episode --relation H R T --root-record FILE --by NAME`; `evidence --episode`;
`snapshot`; `ticket --audit FILE`; `gate --export FILE`; `quarantine --reason`; `withdraw --root`; `next`;
`rebuild --verify` (clean replay of the scope into memory; digests of rows, snapshot, gate and dependencies compared).
Unit tests: the T4 and T5 logic on fixture traces (provider `fixture`), restart, replay after tombstone, single dependency.

## 3. Harness (coordinator): `brain01\run`, sealed labels in `brain01\sealed` (evaluator process only)

`prepare.py` (no torch, no reader): NT3 generator, test pool, seeds `7311xxxx`. Every episode gets its own `build_family`
call (disjoint family groups by construction) and a directed relation sequence used by no other episode; wording not shared
with NT3 files, LEARN01/02 or the probes. Signature: template T = the first template, in seeded order, that the generator
can place in every episode that needs it. Anchor = T's kinship word token; mention = its nearest name (smaller offset on a tie); P = `pattern_id` of that site.

| Split | Cases |
|---|---|
| Donors | d1, d2, d3: k = 4 `distractors`, contain T |
| Calibration | c1 to c4: k = 4 `distractors`, contain T |
| Sealed | s1 clear supported with T; s2, s3 ambiguous (three or more mentions within 8 tokens of T's anchor); s4 no T (irrelevant context); s5 k = 8 with T; s6 `unanswerable` with T (gold null) |
| Fault | f1, f2 with T, scratch scope `kinship_text/brain01.1-scratch`, scratch world |

Freeze 1, before any reading: hashes of design files, kit11 files, engine and app commits, home config; key; site recognizer
hash; ordered opaque ids, roles, family groups, chain digests; digest of the sealed labels; budgets; the T4 table below;
stopping rules. Its digest is `revision`. Then donors are read through the CLI in `observe`, bindings checked against the
generator's family record, `evidence`, `snapshot` (freeze 2 = snapshot digest). Calibration, once: C and probe readings of
c1 to c4 in one warm process, outputs locked by digest, then the evaluator builds `Check` rows and calls `calibrate`; the
ticket is stored whatever its status. No threshold, case or seed changes afterwards.
All arms use the full 64-rule table and `composition.answer` over the episode's reader relations. Links are `p<i>|relation|p<j>`.
Matched D is the only D. A D with all keys is not run: the scorer has three arms and the PLAN-v1 probe measured it (0 changes in 300 stories).

| Test | Procedure | Minutes |
|---|---|---|
| Preflight | `run_checks.py`, `demo_replay.py`, engine and app suites | 3 |
| T1 | CLI on f1: off, E with empty snapshot, E wrong scope, each against the pinned home (`--record` bytes, relations, order, decision); raw sha256 at the hook; one in-process probe on f1 showing that a nonzero recorded cell reaches pointer scores, labelled scratch. Parity failure stops scoring | 4 |
| T2 | donors, snapshot, calibration once, ticket | 4 |
| T3 | warm process, s1 to s6, arm order rotated (CDE, DEC, ECD), fixed exported gate, no writes; CPU and elapsed logged; 2 CLI agreement reads (s1 in D and E); lock, unseal, `panel_report.py`; one changed case replayed with the intervention off | 6 |
| T4 | scratch world, fixed raw capture of f1, table below, D and E | 5 |
| T5 | byte copy of the canonical world: withdraw d1 (old ticket refused, replay of d1 stays withdrawn, snapshot of d2 and d3 eligible, stale ticket still refused, unrelated record alive); withdraw d2 (`insufficient`, gate record recomputed to suppressed); reopen once; `rebuild --verify`; one CLI read showing E equals reference | 3 |

## 4. What E can show when U stays 0, and the active E of T4

If the real gate leaves U = 0: E is shown to stay closed (bit-equal to C on every sealed case, gate record suppressed,
reason `unproven`), and T3's utility result is `inconclusive`. Nothing about benefit or protection under active feedback follows.
T4 therefore builds an active E only in scratch: donor evidence re-admitted under the scratch scope through the ordinary
admission path, and a ticket from `calibrate` on synthetic `Check` rows, marked `synthetic: true` in the audit record, the
gate record and every output. `guard.validate` accepts it in the scratch scope only. Results are reported as "active under
a synthetic ticket", never as real protection; if D shows zero harms the prevented fraction is undefined.

| T4 fault | Predeclared disposition |
|---|---|
| 1. 1,000 replays from the raw capture, D and E | maximum difference from the first assisted weight 0; `unexposed` if the first step is 0; chained misuse in `demo_replay.py` detected |
| 2. 100 copies, renamed sources, inverse, prior-derived descendant, new event id on a tombstoned lineage, one source alone | blocked at admission or collapsed to one root; distinct roots unchanged; one source `insufficient` |
| 3. agreeing weights with a false check; numerically opposed weights; teacher proposal with a correct answer and one extra false edge | E and D off (`conflict`, `no_consensus`); exactly one dependency record; the edge stays `proposed` |
| 4a. same family under two names | caught at admission (lineage) |
| 4b. two distinct families with the same wrong receipt | passes provenance; full effect on D and E recorded; adjudicator vetoes; quarantine persists across reopen; replay shows E off. No immunity claimed |

## 5. Order and stop rules

Builders 1 and 2 in parallel against sections 1 and 2; coordinator writes `prepare.py`, `freeze.py`, `run_t*.py`, `score.py`.
Integration uses fixture traces and at most 2 model reads, charged to T1. The gate and each test run once. At 25 minutes
only scoring continues; at 30 everything stops and `LEDGER.jsonl` holds the exact resume command.

## 6. Corrections to the supplement (its C, D, E and gate stay untouched)

| # | Observation | Decision |
|---|---|---|
| 1 | 48% of the reader's anchors are not the kinship word but a token within 3 of it | Applied inside the site recognizer (stencil window). The supplement allows reuse of the Brain 01 matcher |
| 2 | The supplement does not say how world and direction of the one key are chosen | Applied: world 0, `anchor_to_mention`, from sensitivity on non-scored stories, disclosed in freeze 1 |
| 3 | The gate needs a repaired binding in 3 or 4 cases, while the reader errs on about 0.3 relations per story and the key touches one cell. It can hardly open whatever the rule's merit | Left alone. Labelled extra: the report states how many C errors lay at an exposed site in calibration; with none, the ticket is `unproven` and the note says "gate untestable on this split" |
| 4 | `Q * tanh(gap)` shrinks a gap that is already 0.04: E is about ten times smaller than D | Left alone. Labelled extra: realized `delta`, pointer shift and distance to the nearest flip per case, for D and E (trace only) |
| 5 | A thousand forwards through the CLI would cost hours (about 20 s start-up each) | Applied: raw capture and one warm process, with CLI agreement reads, as the supplement suggests |
| 6 | Imitating earlier weights gives no direction to repair an error | Not applied to E. Tested separately as arm F, `NEXT-RULE.md`, own data, own verdict |
| 7 | With the identity kernel lengths, cone and transport cannot reach the reader | Left alone; recorded in the trace (`psi_identical`) |

## 7. Coordinator's amendments, 27 December 2026, before any freeze and before any scored story existed

1. **Decision.** `composition.answer` composes at most four relations, so it could never answer the k = 8 cases. Every arm, here and in arms F and G, uses the reader's own typed solver on the relations that arm produced (`kinship.solve`, the same 16 type rules, equal to the 64 word rules). It is the same solver in every arm.
2. **Choice of the one signature.** Instead of the first placeable template, the template is chosen on 500 separate development stories (seed `73120001`, never scored): at least 4 occurrences, the reader's own checked binding lies on the site in at least half of them, then the most reading errors on that sentence's pair, then more occurrences, then text order. Reason: on the first placeable template the reader may never point at the site, so no evidence could exist, or never err, so the gate could not open. This favours E. It is a choice of where to test, on other stories, not a choice of scored cases.
3. Stories come from a faster sampler that draws paths directly from a family and applies the study's own acceptance rule. The first sampler was too slow for the time cap.
4. **Donors of arm F.** A rehearsal on 200 development stories gave 11 refuted cells, fewer than the design guessed (about 40 per 300). The 500 development stories, which are never scored, are therefore added to the 300 donors, before the freeze and before any arm F donor was read. The minimum of 5 stories per side, the stop rule, the bound and the scoring are unchanged.
5. **Arm G, one cell.** When an anchor is itself the mention, there is no edge between two places; that re-reading is skipped. Found in rehearsal on development stories.
6. **T4** runs in three separate processes (a repeats, b copies, c disagreement) and repeats 1000 times with invented donor weights, because with the real rehearsal donors no cell moved and a repeat would test nothing. Rehearsal used other cases; its readings are not results.
