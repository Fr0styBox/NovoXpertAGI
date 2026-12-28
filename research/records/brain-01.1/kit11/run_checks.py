"""Offline synthetic preflight only. No network, model, training or private data."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent
REF = ROOT / "parent" / "reference"
sys.path[:0] = [str(ROOT / "src"), str(REF), str(ROOT / "tests")]

if __name__ == "__main__":
    if sys.version_info < (3,10):
        raise SystemExit("Use the project interpreter, Python 3.10+.")
    tests = unittest.TestSuite()
    for folder in (REF, ROOT / "tests"):
        tests.addTests(unittest.TestLoader().discover(str(folder), pattern="test_*.py"))
    ok = unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful()
    print("Synthetic contract checks only. No ERGT inference or measured model gain.")
    raise SystemExit(0 if ok else 1)
