# AI Review 01, fixed before any synthetic scoring
## Contrast (frozen J, seeds 22201 and 22202, one run each, low-span fix)
Input: only the code string; a constant uid, so opaque ids cannot influence alias symbols.
Decision: collect every guards_seen / guards_unseen relation whose head is a `condition` span and whose tail is an `insert_key` or
`append_record` span. If there is at least one and all agree: guards_seen -> present, guards_unseen -> absent. Otherwise abstain with
reason: abstained, no_spans, no_guard_relation, mixed_effects. No parser. Reported by operation. Only add_member is in the reader's
registered profile; write_key and augment_key are outside it, so any answer there is an extrapolation.
## Curriculum
ERGT arm: checkpoint diverse-A1 seed 22201 (lowest seed, documented fit), eval mode, frozen. State: output of the reader's final
LayerNorm, 64 wide: field state + local window + incoming/outgoing edge context. One token per word, so pooling is identity.
Fixed reversible mapping into the native vocabulary: seed=assert when=if copy=copy flip=not ask=return from=from on=True off=False;
entity vNN = <id> with the native alias charge [alias_N]. Newlines are omitted, exactly as in the supplied control. No truncation:
the longest text has at most 104 words, limit 128.
Extra arms, frozen before scoring, none used for selection:
- ergt_perm: same reader, edge matrix permuted per row before the edge context; head refitted.
- ergt_random: same architecture, untrained (torch seed 0), head refitted.
- abstract_control: supplied +-1 lexical window, with every entity replaced by one symbol. Same information as the ERGT mapping.
- ergt_head_on_perm: main head applied to permuted states without refitting.
All use the supplied ridge fit (1.0), decoder and scorer.
