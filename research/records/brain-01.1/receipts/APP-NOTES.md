# Brain 01.1 app package: interface notes

Checkout `<WORK>\brain01\app`, branch `brain01/world-model`, commit `b4a83ab5a7c1c75fb4845e1fc9c8b6f87d54292f`, parent `dbd1dd0`. The owner used by the CLI is `v3.OWNER` (`"cli-owner"`).
Run with `python.exe -B`. No ERGT model was loaded by this package. All numbers in its tests are invented fixtures.

## 1. Python functions (`from core.orchestration import guard`)

`world` is `core.orchestration.world.World(path)`. `key` is a `guard.pattern({"scope","pattern","world","direction"})` or that dict.
Every writing function returns a dict with `ok`; a refusal has `ok: False`, `status`, `reason`. Malformed arguments raise `ValueError`.

```python
guard.admit_episode(world, owner, scope, episode, role, *, region, group=None, chain=None, reader=None, derived_from=None, by="harness")
    # role: donor | calibration | sealed | fault. region: reader.Region. chain: any digest text. -> root, commit, distinct_roots
guard.root_of(world, owner, episode)                       # -> "family:<group>" of the lineage, or None
guard.propose(world, owner, scope, episode, relation, by)  # a teacher's edge: stays a proposal. -> record
guard.check_binding(world, owner, scope, episode, relation, root_record, by, *, record=None)   # -> verdict, receipt, claim, state, dependencies
guard.admit_evidence(world, owner, scope, episode, key)    # -> event, root, raw, sites, checked
guard.snapshot(world, owner, key, *, revision=None, cutoff=None, by="harness")   # -> digest, status, q, entries, outcome, ...
guard.store_ticket(world, owner, key, audit, *, by="evaluator")                  # -> ticket (dict), u, synthetic, audit
guard.validate(world, owner, key, *, episode=None, root=None)                    # -> Gate, read only
guard.record_gate(world, owner, key, episode, arm, *, gate=None, by="guard")     # arm: D | E
guard.refresh_gates(world, owner, key)                     # -> number of gate records that changed
guard.quarantine(world, owner, key, reason, *, audit=None, by="guard")
guard.conflict_dependency(world, owner, key, cause, *, local_check=True)         # cause: pattern_conflict | opposed_shift
guard.pending(world, owner, scope)                         # -> list of open dependencies
guard.withdraw_root(world, owner, root, by, *, scope, refresh=True)              # -> withdrawn (keys), count, gates_changed
guard.rebuild_verify(world, owner, scope)                  # -> digests{rows,snapshots,gates,dependencies}, ...
guard.export_request(gate, mode)                           # mode: observe | D | E -> context["experience"]
guard.trace_problem(trace, request)                        # -> None or geometry_missing | geometry_mismatch
World.rows(owner, scope=None); World.history(owner)        # read only
store_reading(world, owner, scope, region, result, *, revision=1, evidence=None, episode=None)  # -> Stored(.., trace, trace_outcome)
```

`Gate` fields: `key, snapshot, events, revoked, conflict, quarantined, ticket, suspended, synthetic, reasons, generation`.
Properties: `permitted` (arm E may move a weight), `matched` (what D needs), `allows(arm)`, `summary()`.
Reasons: `quarantined, conflict, no_snapshot, snapshot_changed, insufficient, dependent, no_ticket, stale_ticket, ticket_without_audit,
synthetic_ticket, unproven, harmful, donor_lineage, unknown_lineage, unreadable_records`.

### JSON inputs

```json
{"schema": "novoxpert.family-record/1", "episode": "d1", "group": "g-d1", "links": [["P1", "brother", "P2"]], "complete": true}
{"schema": "novoxpert.calibration-audit/1", "run": "run-1", "snapshot_digest": "<64 hex>", "synthetic": false,
 "calibration_ids": ["c1", "c2", "c3"], "held_out_ids": ["s1", "s2", "s3", "s4"], "readings": ["<sha256 of each locked reading>"],
 "checks": [{"episode": "c1", "changed_cell": true, "gold_links": ["a"], "c_links": [], "probe_links": ["a"], "gold": "x", "c": null, "probe": "x"}]}
```

`check_binding` computes the verdict itself; `store_ticket` computes the ticket itself with the kit's `calibrate`. Only counts and digests of the audit are stored, not links or answers.
List both directions in `links` (the gold relation set), otherwise a correct reverse relation gets a false check.

### Reading in process (scratch or canonical)

Put the engine's trace in `reader["geometry"]`, then
`result = check_response(response, region, provider="ergt")` and `store_reading(..., result, episode=ID)`.
`trace["bindings"]` must be in the order of `reading["bindings"]`, as the engine and the home program produce them.
A fixture result must use `provider="fixture"`; it can give evidence in the scratch scope only.

## 2. CLI (`python -B applications/cli/v3.py ...`)

```
read kinship_text --text-file F --source SRC --gender A=female ... --question A B --world W --scope S
     --experience off|observe|D|E --episode ID --role R --group G [--chain DIGEST] [--derived-from ID]
     [--pattern P] [--field-world 0] [--direction anchor_to_mention]
check-binding --world W --scope S --episode ID --relation H R T --root-record FILE --by NAME [--record REC]
evidence      --world W --scope S --episode ID          [--pattern P ...]
snapshot      --world W --scope S [--revision DIGEST]   [--pattern P ...]
ticket        --world W --scope S --audit FILE          [--pattern P ...]
gate          --world W --scope S [--export FILE]       [--pattern P ...]
quarantine    --world W --scope S --reason TEXT         [--pattern P ...]
withdraw      --world W --scope S --root family:G --by NAME
next          --world W --scope S
rebuild       --world W --scope S --verify
```

Exit codes: 0 done, 1 refused, 2 malformed. `--pattern` may be omitted once the scope knows exactly one key; the first `observe` needs it.
`gate --export` writes `{"gate": summary, "requests": {"observe","D","E"}}`; `requests.E` is the ready `context.experience`.
A read returns the full trace in `experience.trace`, the gate summary in `experience.gate`.
T1: empty snapshot = any E read before `snapshot`; wrong scope = E read with another `--scope` and an explicit `--pattern`.

## 3. Worked example (fixture trace, scratch scope, synthetic ticket; executed, output as shown)

```python
for name, raw in (("d1", .8), ("d2", .9)):
    r = region(name)                      # helpers from tests/integration/test_guard.py
    guard.admit_episode(w, OWNER, SCOPE, name, "donor", region=r, group="g-" + name, chain="chain-" + name, reader="fixture/1")
    result = check_response(answer(r, name, trace(asdict(KEY), raw), "fixture/1"), r, provider="fixture")
    store_reading(w, OWNER, SCOPE, r, result, episode=name)
    guard.check_binding(w, OWNER, SCOPE, name, edge(name), record(name, "g-" + name), "family-checker")
    guard.admit_evidence(w, OWNER, SCOPE, name, KEY)
view = guard.snapshot(w, OWNER, KEY, revision="freeze-1")   # eligible, q 0.5; gate reasons ('no_ticket',)
guard.store_ticket(w, OWNER, KEY, audit(view["digest"]))    # permitted (synthetic)
gate = guard.validate(w, OWNER, KEY)                        # permitted True, synthetic True
guard.export_request(gate, "E")                             # contract, key, mode, scope, snapshot, suspended, ticket
guard.withdraw_root(w, OWNER, "family:g-d1", "operator", scope=SCOPE)   # 5 records withdrawn
guard.validate(w, OWNER, KEY).reasons                       # ('snapshot_changed', 'insufficient', 'stale_ticket')
guard.rebuild_verify(w, OWNER, SCOPE)["status"]             # verified
```

In the T4 test the open gate moves 0.4 to 0.423626 (two roots at 0.8 and 0.9), as the kit states.

## 4. Decisions where the plan left room, and deviations

1. **Private module names.** The vendored kit modules load as `core.orchestration._brain01.*`, not under the plain names, because the engine
   refuses a second module of the same name and the harness needs both in one process. Do not pass engine objects to `guard`; cross with JSON.
2. **`World.history`** (every row ever admitted) is a second read-only addition. Lineage, tombstones and quarantines must see withdrawn rows.
3. **`--group`, `--chain`, `--derived-from`, `--pattern`** on `read`: the plan's line had no source for the family group or the key.
   An E or D read without a known lineage is suspended (`unknown_lineage`), so always pass `--group`.
4. **Lineage** joins episodes by group, region digest, text without source name, chain digest or parent. An equal chain digest means one root,
   so episodes that must be independent need different chain digests. An episode may not join a lineage of another role in the same scope.
5. **Second episode of one root** gives no evidence (`duplicate_root`) instead of turning the snapshot into `conflict`.
6. **Prior-derived** evidence is refused, not stored with `prior_derived = True`. Any D or E trace in the lineage counts.
7. **`conflict`** needs opposite or disputed checks on one donor binding at the key. A donor relation that was only ever refuted gives no
   evidence and no conflict; otherwise each ordinary reader error at a site would block the pattern.
8. **A refuted relation** that was already supported becomes `disputed`; one that was not stays `proposed`.
9. **Evidence `commit`** is the journal generation at evidence admission. Evidence after a snapshot's cutoff waits for a new snapshot.
   A repeated `snapshot` with nothing new returns the stored one and keeps the ticket.
10. **Trace record id** also covers `ticket_valid` and `suspended`, so a replay after quarantine is not a false conflict.
11. **Arm D has no suspension in the engine.** The CLI refuses a D read (`gate_closed`) when the snapshot is eligible but the pattern is
    quarantined or the lineage unknown. In process, `export_request(gate, "D")` is not blocked: check `gate.matched`.
12. **Tombstones are owner-wide**, so withdrawing any root changes the snapshot digest of every scope and expires its ticket. This is stricter
    than needed. Unrelated evidence stays.
13. **A stored gate is recomputed** after withdrawal, quarantine, conflict and a new snapshot, as a new revision.
14. **A rejected trace** stores the reference reading, but the command exits 1 with `experience_rejected`.
15. **Withdrawal** also withdraws the relations read from that source, unless a person confirmed one separately, and rules resting on them.
16. Donor evidence with several checked sites uses the first in the recognizer's order; `sites` and `checked` report the counts.

## 5. Limits

- Receipts and names are recorded, not authenticated. Two checkers with the same mistake pass (T4 4b) until a quarantine.
- `run` identity stops reuse of one audit. Nothing stops an operator who invents a new run on the same cases after a new snapshot.
- Field names were compared by reading the engine source. No trace of the real engine went through `parse_geometry` in this package.
