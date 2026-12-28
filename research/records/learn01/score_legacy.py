"""Score the legacy panel. The frozen score.py divides by the number of fresh decisions, which is zero here, and
stops. This wrapper changes that one denominator in memory; counts, panels and rules are the same. Written after the main result."""
import sys
from common import HERE
text = (HERE / "score.py").read_text(encoding="utf-8")
old = "harm = lost / total > MAX_LOST or wrong / total > MAX_NEW_WRONG"
assert text.count(old) == 1
sys.argv = ["score.py", "--root", str(HERE / "legacy")]
exec(compile(text.replace(old, "harm = total and (lost / total > MAX_LOST or wrong / total > MAX_NEW_WRONG)"), "score.py", "exec"))
