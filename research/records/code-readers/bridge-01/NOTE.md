# W1 Bridge 01

**Result: local bridge passed on these fixtures.** With one opt-in check, a correct learned relation now yields a verified, executable-checked recommendation on W1 in both seeds.

The profile permits an unused position. The block came from the private reader worker, which reports every unlinked span as open. The opt-in check removes only that item, after proving from the source that the loop index is unused.

| Seed, source | F unchanged | F candidate | J unchanged | J candidate |
|---|---|---|---|---|
| 22201 W1 | disputed | disputed | abstain | **preview** |
| 22202 W1 | abstain | **preview** | abstain | **preview** |
| 22201 opposite | abstain | abstain | abstain | abstain |
| 22202 opposite | disputed | disputed | abstain | abstain |

- **What J adds:** one case, seed 22201 W1. On seed 22202 the gain comes from the policy alone.
- **The preview:** a proposed probe check. Execution keeps the rows the finding predicts and differs from the intended result.
- **Controls:** 16 of 16 pass, including a renamed index, a read index, a missing link, incomplete scope and a stale proof. They are synthetic gate controls, not model scores.
- **Rollback:** withdrawing the proof restores J's abstention; journal withdrawal matches a clean journal.
- **Limits:** two hand-written fixtures; lesson and facts are hand-typed. The seen-only branch never ran from an empty set.

**Decision.** Keep the check opt-in and private, and close this check. Next: a verified lesson that a second isolated workspace applies to a fresh case and retracts when the evidence changes. Adopting the exemption in the product would need a written rule, because the reader port currently treats any open item as ambiguity.

Elapsed 227 s of 1800 s; no training, GPU, network, repository change or external write.
