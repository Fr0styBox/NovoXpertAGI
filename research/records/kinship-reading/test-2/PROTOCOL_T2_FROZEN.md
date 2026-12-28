# Frozen protocol, Test 2: does a lesson learned in one domain transfer to a structurally identical problem in another domain, and does ERGT's geometric reader carry it better than a Transformer reader?

Written 2026-12-23, before generating data or training. Hash in PROTOCOL_T2.sha256.

## Task (mirrors the shop -> device -> reboot example of the NovoXpertAGI design; synthetic, author-written)
Short reports with bracketed identifiers. Three relation types (each with its inverse) between identifiers:
- `issuer`: stream or issuer X takes its numbers from issuer Y (chains allowed: Y may itself take numbers from Z);
- `container`: X is part of Y (organisational membership; a distractor for uniqueness);
- `resetter`: issuer Y restarts the count of stream X (daily close in shops, reboot in devices).
Question per report: two items of streams S1 and S2 carry the same number. Duplicate?
Gold decision (lesson v2): scope(S) = top of the issuer chain of S. If scope(S1) != scope(S2): NOT duplicate.
If equal and no reset touches S1 or S2: DUPLICATE. If equal and a reset touches S1 or S2: ABSTAIN (number alone
is insufficient; needs the restart epoch).

## Domains (disjoint content nouns; shared or held-out sentence frames)
- A (shop): training domain. Nouns: store, branch, till, register, order, receipt, invoice, mall, franchise...
- B_shared: device nouns (gateway, sensor, node, packet, message, controller, firmware...), training frames.
- B_para: device nouns AND paraphrased frames never seen in training.
- C_reset: device nouns, training frames, half the reports have a reset on the shared scope (gold ABSTAIN),
  half are plain SAME-scope duplicates.
Train: 4,000 A reports. Eval panels: A_dev 300, B_shared 300, B_para 300, C_reset 300 (generator seed fixed;
eval seeds disjoint from train seed).

## Readers (trained on A only, identical data, steps, batch, lr schedule; GloVe-100 frozen vectors + learned map,
so unseen device words keep pretrained vectors)
- ERGT: `ergt_text.model.ERGTText`, kernel identity (= ERGT main configuration), pair reader with induced edge
  weights, hidden 64.
- Transformer: `TransformerText` mode arm_b (same pair reader, no edge weights), hidden 64, 4 layers.
Seeds: 3 per reader (fewer if CPU time runs out; reported). No tuning on B or C panels.

## Lessons (SIMULATED teaching: written by Claude from the design document's example; labelled as such)
- NAIVE (no lesson): same number => duplicate.
- v1 (user 1, shop): duplicate iff same issuer-chain top. No reset clause.
- v2 (after user 3's reboot case): v1 + abstain if a reset touches either stream.
Lessons are stated over relation TYPES and executed on each reader's predicted graph.
Retrieval controls deciding whether the lesson is used at all:
- STRUCT: fire when the read graph contains an `issuer` edge on both queried streams.
- LEX: fire when the report shares >= 2 content words with the lesson text written in shop words
  ("order numbers are unique only within the store or till that issues them").
When a trigger does not fire, the NAIVE decision is used.
- GOLD: lesson v2 on the gold graph (upper bound, = 100% by construction).

## Scored
Per panel x reader x seed x arm: correct, wrong acceptance (DUPLICATE/NOT answered wrongly, or answered when gold is
ABSTAIN), abstention on answerable; relation-reading graph exactness. Primary contrasts, fixed now:
1. Transfer: v2+STRUCT correct on B_shared and B_para vs A_dev (domain-shift drop), ERGT vs Transformer.
2. Retrieval: STRUCT vs LEX on B panels.
3. Refinement: on C_reset, v1 wrong acceptances vs v2.
4. Negative transfer: NAIVE vs v2 on all panels (does the lesson ever hurt?).

## Budget
CPU, 1 thread where possible; total training time target <= 40 min. If a reader fails to learn A (graph exactness on
A_dev < 0.8), report as failed, do not tune on B/C.
