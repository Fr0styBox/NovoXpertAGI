# Seed 01

**Verdict as recorded:** the reader failed the fit screen, did not transfer and showed no edge benefit.

**Question.** Can a small reader on the ERGT substrate learn the graph of a duplicate-filter function from 12 examples, and read renamed and changed ones?

**Result.** 8 of 12 exact graphs on the training rows (10 needed). 0 of 24 on held-out rows. Permuting the edges changed no outcome. The reader abstained on every unseen name and accepted no wrong answer. The path from the reader to the stored observations worked.

**Simulated.** All code snippets are invented. **Limits.** One seed, 12 training rows.

**Files.** [PROTOCOL.md](PROTOCOL.md) (frozen before fitting), [NOTE.md](NOTE.md), [metrics.json](metrics.json). A paragraph and three fields about selecting rows for human review were removed.

**Rerun.** Not possible from here: the panel came with a task kit that is not published. The reader code is in [shared-code](../shared-code/README.md).
