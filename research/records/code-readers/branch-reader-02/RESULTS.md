# Branch Reader 02 | final result, 2026-12-24: undertrained, no conclusion
One fit completed (E-22401, 350 steps). The registered validity rule needs 90% on near rows; it reached 110/128 (85.9%). The run stopped as planned. D-22401, E-22402 and D-22402 were not trained, so there is no comparison of edges with order.

| Panel | Octet rows | Complete octets | Quartets | Wrong acceptances (after, other) |
|---|---|---|---|---|
| near | 110/128 (85.9%) | 11/16 | 22/32 | 0/16, 0/16 |
| far | 76/256 (29.7%) | 0/32 | 0/64 | 2/32, 0/32 |
| novel | 186/256 (72.7%) | 13/32 | 28/64 | 0/32, 5/32 |

Both scorers agree. An `ast` parser derives all 800 labels correctly and is a reference, not an arm. Descriptive only: on far rows the model abstained on 160 of 256 and got 0 of 128 `else` rows. The condition head was right on every octet row.
**A flaw of the design, found afterwards from data only (exploratory):** in training, a long distance from condition to update mostly meant "no effect". Median gap: 23 tokens for octet rows, 40 for rows without an effect; far octet rows have 42. The auxiliary head put 181 of 256 far rows outside the target. The far failure may come from this and must not be read as a limit of ERGT.
**Checks that passed:** gates G1 to G4; with edges zeroed, the trained model has no path from outside the 3-token window (4.8e-07), so the edges are its only long-range route.
**Run history:** gate runs 1 to 3 led to generator changes before any training. The first start of E-22401 was killed after about 200 steps by the host memory guard, because a review script of ours used 4.4 GB. It restarted from step 0 with unchanged frozen files. Numerical time about 27 minutes of 60, retries included.
