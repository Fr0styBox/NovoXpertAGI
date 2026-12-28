# Amendment A1 (written after a 10-step speed probe, before any full training or scoring)
- Each reader keeps its registered NT3 family recipe instead of identical lr/batch: ERGT lr 2.5e-3 batch 8,
  Transformer lr 5e-4 batch 32 (NT3 train.py RECIPES). Matched data: both see 12,000 training reports
  (ERGT 1,500 steps x 8; Transformer 375 steps x 32). Same cosine-tail schedule, grad clip 1.0, offsets 0-32.
- Reason: identical lr would favour one family; NT3 tuned these per family. CPU: 2 threads per run, 6 runs in parallel.
