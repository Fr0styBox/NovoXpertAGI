# Branch Reader 01 | final result, 2026-12-24
This file supersedes results.json, which was written before arm D ran. Numbers come from the independent scorer in work/verify01/verify.py.

| Arm, seed | Near octet rows | Far octet rows | Complete far octets | Wrong acceptances, far | Decoy rows |
|---|---|---|---|---|---|
| E induced edges, 22301 | 192/192 | 337/384 (87.8%) | 25/48 | 10/96 | 9/96 |
| E induced edges, 22302 | 192/192 | 311/384 (81.0%) | 12/48 | 18/96 | 12/96 |
| D order only, 22301 | 192/192 | 224/384 (58.3%) | 0/48 | 60/96 | 7/96 |
| D order only, 22302 | 192/192 | 260/384 (67.7%) | 7/48 | 33/96 | 8/96 |
| N no edges, 22301 | 85.4% | 23.2% | 0/48 | 40/96 | 11.5% |
| N no edges, 22302 | 85.4% | 30.5% | 0/48 | 32/96 | 1.0% |

**Registered rules that fire in both seeds:** edges contribute across distance (E-N 64.6 and 50.5 points); induced geometry contributes beyond token order (E-D 29.5 and 13.3).
**Edge knockout, exploratory:** removing edges to the if/else markers costs 11.2 and 9.1 points; removing as many filler edges costs 3.7 and 1.1. The gap, 7.5 and 8.0, misses the 10-point line written beforehand. Removing all nonlocal edges leaves 49.7%, and keeping only the marker edges does not help (48.2, 49.7). The model uses its nonlocal edges, but diffusely, not as a clean link to the governing branch.
**Limits:** absolute position leaks (one filler before the `if` drops E from 48/48 to 24/48 and 6/48 on near rows); `other` rows are recognisable by an extra parameter; near repeats training structures; every arm fails decoys; endpoints are given; one template; two seeds. D's edge mass grows with length about as much as E's (26% against 22% and 34%), so size alone does not obviously explain its failure.
**Protocol notes:** D was run after E and N were known, by Amendment A2, with frozen code. Compute was about 58 minutes, over the 40 planned.
