"""One reading per story with the frozen reader (the reading code of 01.6, unchanged). Opens no label. python -B read17.py [folder]"""
import sys
sys.path[:0] = ["<WORK>/brain016/run"]
from pathlib import Path
import read16
read16.main(900, Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent)
