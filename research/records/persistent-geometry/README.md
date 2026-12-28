# Memory inside the geometry (clean summary)

**Verdict as recorded:** a stored geometry can be read in parts, updated and undone exactly. New evidence changed it in 30 of 30 cases and changed **no decision**. Recorded in December 2026, before the brain studies.

This page is a summary written for publication. The original notes and code are not here.

**Question.** ERGT builds a weighted graph for each input. Can that graph be kept, extended and corrected instead of rebuilt? And does a correction reach the answer?

| Test, on the structured problem reader of ERGT | Result |
|---|---|
| Read a problem in regions and join them | Same facts and decision on 8 of 8. At 683 tokens peak memory fell from 785 to 276 MiB and CPU time by 35 to 37 %. At 123 tokens it was 148 % slower |
| Update one token instead of rebuilding | At 683 tokens a rebuild takes 3.7 to 6.1 times as long. Every update equalled a rebuild and could be undone |
| New evidence about an old region | Edge weights and links changed in 30 of 30 cases, no admitted fact and no decision |
| Memory of relations against memory of tokens | Relations separated 6 of 6 histories, tokens 0 of 6 |
| Bring stored knowledge back as a field inside the reader | 0 of 12 cases right |
| Bring it back as stored events | 12 of 12 right |

**What it means.** A visible change of the geometry is not evidence of a better decision. Stored **events** carried knowledge back and stored fields did not. This is why the later design keeps events, rules and sources in a journal beside the reader. [Brain 01.1](../brain-01.1/README.md) asked the question again on kinship text, and a stored edge weight repaired nothing there either.

**A correction.** An earlier summary said that a rebuild takes 3.5 to 5 times as long. The raw file gives 3.7 to 6.1.

**Simulated.** Synthetic problems. The stored events came from an earlier reading and say nothing about discovery. **Limits.** Eight problems, one machine, mostly one run each. Below about 220 tokens regional reading is slower. The method is not in the application. It was not tested on a reader whose answers depend on the weights.

**Rerun.** Not possible from here.
