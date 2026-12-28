# Lesson Transfer 01

**Verdict: partial.** A lesson triggered by a verified failure in A gave B a useful check, and B withdrew it when A withdrew its evidence. The derivation criterion is not met.

**What worked, in both pairings (18 of 18 decisions)**

| B case | B0, none | B1, unrelated lesson | B2, A's lesson |
|---|---|---|---|
| Defect | no preview | no preview | **verified probe exposing the lost record** |
| Correct implementation | no preview | no preview | no preview |
| Different intent | no preview | no preview | no preview |

- No false previews and no negative transfer.
- Without A's execution evidence no lesson was issued.
- Removing B's own component relation removed the preview.
- After withdrawal and a process restart B matched a clean state with no lesson; a replay of the old lesson was refused as stale; local knowledge and an unrelated claim survived.
- The payload is 703 bytes with no field names, values or source from A.

**What did not**
- **The lesson is a template.** The product has no derivation step, and the only permitted guard shape is fixed. The payload would be the same for any A failure of this class. A's experience decides that it is sent, not what it says.
- Export used a private adapter; owner approval and authentication were simulated.
- One author wrote both sides. B's facts already state the field's namespace, and no simple requirement-versus-key rule or parser-only route was run for comparison.

**Next decision:** whether to build mechanical lesson derivation before any further transfer claim.

Elapsed 199 s of 1800 s; no training, GPU, network or repository change.
