# Store candidate

Base `b4a83ab`, candidate `b3551ea0fe5402dbfcefc00daa5bf2c92e2f5290` on an isolated clone. Not merged, not pushed.

```
 core/orchestration/world.py           | 265 +++++++++++++++++++++++++++++++++-
 tests/integration/test_world_roots.py | 236 ++++++++++++++++++++++++++++++
 2 files changed, 498 insertions(+), 3 deletions(-)
```

An old file opens and projects unchanged. Its first binding makes it schema v2, which older code refuses, because older code would ignore revocations.
- Every bound record names complete support sets of canonical roots. The root of a receipt comes from a local register (story -> family), never from the record. A derivative names its upstream records in the same scope and inherits their roots. A lesson has one set per minimal group of receipts for which the gate, run on that group alone, admits the rule.
- `revoke_root(owner, scope, root)` is permanent and valid before any arrival. `withdraw` on a receipt revokes its root; `remove_alias` deletes a name only.
- Two live records of one root with different evidence: disputed, inactive. Unknown origin: quarantined. A record that names sources waits and settles when they arrive. A binding never changes.
- A record is live while one set is wholly live and has the quorum. A learned rule carries the digest of the live origins it was computed from; if they moved, the target process does not serve it until the gate has run again.
- Limits: a dishonest register or a source that claims a new family is not detected. Revocation is per scope by design.
Done before this freeze: the recorded failure reproduced with the old code on 12 branches, the same files replayed on the new code, 16 root tests (all 5,040 orders of seven events), the app's store tests.


New tables: `bindings` (record, scope, complete support sets, quorum), `root_floors` (permanent revocations), `pending` (records waiting for their sources).
New calls: `admit_evidence`, `bind`, `revoke_root`, `remove_alias`, `evidence`; `withdraw` on a receipt revokes its origin.
