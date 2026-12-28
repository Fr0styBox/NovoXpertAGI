# Shared code of the code-reader studies

- `codereader2.py`: the reader used from Seed 02 on. `train2.py`, `predict2.py`: its training and prediction. `gen.py`, `gen3.py`: generators of original synthetic Python, which is never executed. `score3.py`: the graph scorer.
- `reader/`: the first reader, of Seed 01.
- `nt3/ergt_text/`: a two-line compatibility name for the ERGT engine. No engine code is included.

Training and prediction need PyTorch and the ERGT engine on `PYTHONPATH`. `gen.py` also expects a file of the original task kit under `<WORK>`, which is not published.
