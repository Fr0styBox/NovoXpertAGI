"""The frozen panel builder, only its 170 s stop removed, run in full with fresh pools into check\\; then every output file compared with the panel in use."""
import sys; sys.path[:0] = ["<WORK>/brain016/run"]
from common16 import *
import types, pickle
src = (HERE / "make16.py").read_text(encoding="utf-8")
assert src.count("began > 170") == 1
m = types.ModuleType("frozen_make16"); m.__file__ = str(HERE / "make16.py")
exec(compile(src.replace("began > 170", "began > 10 ** 9"), "make16.py", "exec"), m.__dict__)
T = BASE / "check"; (T / "run").mkdir(parents=True, exist_ok=True); (T / "sealed").mkdir(exist_ok=True)
with ledger("frozen panel builder without its stop, full comparison"):
    m.main(T / "run", T / "sealed", seconds=(600, 300))
    res = {f: sha(T / d / f) == sha(BASE / d / f) for d, fs in (("run", ("items.json", "donors.json", "banks.json", "indexes.json", "siblings.json", "registry.json", "episodes.json")), ("sealed", ("receipts.json", "checker.json", "gold.json", "infeasible.json"))) for f in fs}
save(T / "result.json", res); print(res, "ALL SAME" if all(res.values()) else "DIFFERENT")
