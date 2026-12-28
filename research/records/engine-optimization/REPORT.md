# ERGT optimization report

Closed on 25 December 2026 (UTC). It follows an earlier audit of what the application used from the engine.

## Conclusion

One verified speed improvement moved from the research code into the engine that NovoXpertAGI uses. It returns identical outputs and shortens long A3 readings. Memory use is the same as before. Other candidates showed no benefit or are not ready.

| Question | Answer |
| --- | --- |
| Adopted | Frontier closure for A3 |
| Outputs changed | None on 77 of 77 fixed problems, compared bit by bit |
| Model time on 363 and 719 tokens | 34 to 41 percent lower |
| Whole request on the same inputs | 16 to 21 percent lower, ranges overlap |
| Peak memory | Unchanged |
| Runs in an ordinary command | Yes, observed by a counter |
| Correct answers that became wrong | None |

## What was recovered

1. **Frontier closure.** It existed in the research code. The application used an older engine without it.
2. **Decision and costs.** The engine computed them, but the worker dropped them. The worker now returns both.
3. **Real requests.** A `read` command reaches ERGT. Before, ordinary commands used an invented rehearsal.
4. **Stored knowledge.** Confirm, teach, ask and withdraw are ordinary commands.
5. **Round-01 modules** for value flow, admission and lessons are in the private line with their tests. The planning module is held back for review.

## Equality

The rule was fixed before the run: same names, types, shapes and bytes, with zero tolerance.

| Compared with the pinned engine | Equal |
| --- | --- |
| New library, REFERENCE | 77 of 77 |
| New library, OPTIMIZED | 77 of 77 |
| Tiling, and tiling with the frontier | 77 of 77 each |
| Research code | 68 of 68 comparable |
| Original study core, same weights | 56 of 56 comparable |

The panel has 40 A3 problems with 4 to 32 steps, 16 edited versions, 12 kinship stories and 9 inputs that must be refused. It covers chains and branches, supported and unsupported questions, removed and changed relations, renamed entities and swapped candidates.

The panel ran at commit `ab80520`. The clean library `09379dc` differs from it in one docstring line, checked by comparing both source trees. The request benchmark and the application checks ran on `09379dc` itself.

## Not adopted

| Candidate | Reason |
| --- | --- |
| Pair-distance tiling | Equal outputs, no reliable gain, 4 to 6 percent more memory at 363 tokens |
| Reduced output | Lacks fields that the reader needs |
| Reading in regions | Tested on few inputs, slower on short ones. The best lead for lower memory on long texts |
| Updating after a small edit | Needs a process that stays alive between requests |
| Reuse between requests | No gain in earlier tests |
| Designs with fewer worlds | Failed their equivalence rule |
| Hard question selection, other A3 seed or variant | They change answers, so they need their own registered test |

`INCREMENTAL` and `EXPERIMENTAL` exist as names only. They run the reference path and say so.

## Limits

- Equality was gated at two threads, the application's setting. The planned one-thread subset was not run.
- Equality on 77 problems is strong evidence, not a proof for every input.
- The regional and incremental panel in the plan was not run, because neither method was a candidate for this version.
- The recorded queues took 118 minutes of the five-hour limit. Unit tests and the end-to-end check came on top and were not all timed.
- Timing limits are listed in the performance comparison.

## Versions

| Item | Commit |
| --- | --- |
| ERGT-Core, `perf/profiles` | `09379dc0821ed6ca6cff5a90e7b6a84d51d1d1df` |
| ERGT-Core, `main` | `151b25e3b9aa764b3890b3f0ddec02e59fe0e620` |
| Private application line, `integrate/runtime-and-evidence` | `823e6d737df121abf93c70765c5214ad5a23a64c` |
| Public NovoXpertAGI, `main` | `0624372ccf9c089419ccd7a772156f71d3486c24`, unchanged |

## Next

1. Read long texts in regions, with a size limit fixed in advance and a wider equality panel.
2. Keep one worker process alive between requests. Loading takes most of the time on short texts.
3. Choose the served A3 checkpoint by a rule fixed on development data.

A stronger server is needed for new training and for long inputs beyond the present limit, not for these three steps.
