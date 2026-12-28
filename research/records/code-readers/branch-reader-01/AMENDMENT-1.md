# Amendment A1 | written before any code or fit, 2026-12-24

1. **Decoy panel, secondary, never decisive.** 12 octets, near distances, with an unrelated `if c:` / `else:` block (body `c = 0`) placed in the loop before the real condition.
   Reason: without decoys, "an `else` appears somewhere earlier" is enough to read the branch, so the order-only arm D may solve the main panel. All arms are trained without decoys, so a failure here limits scope and does not rank arms.
2. **Hard stop.** No new fit starts after 15:10Z. All compute ends by 15:20Z. The session ends 15:34Z.
3. A fit that is interrupted is reported as interrupted. It is never restarted to get a better number.
4. Save per-row predictions with row IDs, and keep gold in a separate file, so that a separate agent can recompute every metric.
5. If D >= E - 10, the reported claim must say that ERGT geometry showed no added value over token order on this task.
