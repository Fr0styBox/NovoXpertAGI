# Engine notes, Brain 01.1

Engine `f80be39057d40170de23c165d4e2302362e74654`, branch `brain01/experience-hook`, in `<WORK>\brain01\engine`.
Reader version: `ergt-nt3/f80be39057d4/a94606f4a7cf`. Set `ERGT_HOME` as in `home\config.json` before loading the checkpoint.

## Calls (`from ergt.nt3 import experience`)

```python
sites(tokens, mention_positions) -> [(anchor, mention, pattern_id)]          # at most 512
site_classes(tokens, mention_positions) -> [(anchor, mention, class 0..15)]  # same order as sites
site_class(tokens, anchor, mention) -> int | None                            # None beyond 8 tokens
read(reader, text, genders, query, story_id, raw_request, *, allow_probe=False) -> (record, trace)
capture(reader, text, genders, query, story_id="story") -> Capture           # one substrate pass
replay(reader, captured, raw_request, *, allow_probe=False) -> (record, trace)
Capture: .record (reference) .bindings .sites .raw_sha256 .raw_tensor() .valid .batch.stories[0].tokens / .mention_positions
```

## Example

```python
reader = NT3Reader.from_checkpoint(path)
cap = experience.capture(reader, text, genders, ("A", "B"), "case-1")
raw = cap.raw_tensor()                                  # [1, 8, T, T], a private copy
deltas = [[w, *cell, 0.1] for a, m, _ in cap.sites for w in (0, 4) for cell in ((a, m), (m, a))]
record, trace = experience.replay(reader, cap, {"mode": "F", "deltas": deltas})   # list or float64 tensor [N, 4]
```

`{"mode": "F", "deltas": []}` gives the reference reading (arm C) with bindings and needs no key. `observe` needs `contract`
(`brain01.1/1`), `mode`, `scope`, `key`. D, E and probe need every field of PLAN-11 section 1; ticket and suspended are null and false for probe.

## Trace

- `cells`: `[world,row,col,before,after_cast,reason,gap,delta]`, one row per projected site, the first 2,000. F: `gap` is null.
- `bindings`: `event, source, target` (index in `genders` order), `relation, anchor, slot, source_mention, target_mention` (token
  positions), `margin` `[source, target]` (own minus best rival, log-prob), `score_margin, source_top2, target_top2, weights, on_site`.
  `weights` are always the raw ones, `{"source": [[8 anchor->mention],[8 mention->anchor]], "target": ...}`.
  `on_site`: at least one of the two (anchor, mention) pairs is a site of the key's pattern (F: any site). Check the single pair in `site_list`.
- `first_difference` is the earliest stage that differs, so `pointer_scores` for nearly every changed cell. `stages_changed` lists all stages.
- `status`: `observed`, `applied` (also with 0 changed cells) or `rejected` with `reason`; the record is then the reference record.

## Behaviour to know

- D ignores the ticket and `suspended`, as in the plan's formula. A caller that wants D off must send a conflict or an ineligible snapshot.
- An altered capture or another checkpoint raises `CaptureError`: no reading is returned. `capture` raises `ValueError` for another kernel.
- F works only in `replay`. Probe needs `allow_probe=True`. The reader program answers `invalid_request/experience_mode` to both.
- "Sentence end between" in `site_class` means strictly between the two tokens.
- A replay still tokenises the story and runs the unmodified solver. Median with the checkpoint, on a shared machine:
  k=4 capture 81 ms, replay 21 ms, F 24 ms; k=8 capture 434 ms, replay 158 ms, F 198 ms.

## Open

- `tests/test_profiles.py` has one failing test: it fixes the exact list of files under `src`, and three were added. Not edited.
  `check_experience.py` makes the same check with the three files listed; every earlier file keeps its blob.
- Parity with the checkpoint covers 45 stories, not 100, and the direct edge comparison on them is unmeasured. See `home\PARITY.json`.
  `python -B <WORK>\brain01\home\parity.py process` measures the edge comparison (about 110 s, about 50 stories). For all 100, raise `LIMIT` to about 200.
