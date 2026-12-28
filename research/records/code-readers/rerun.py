"""Run four studies again from their stored readings: Induce 01, Live Fact 01, Bridge 01 and Lesson Transfer 01.

    python -B rerun.py                      all four, a few minutes
    python -B rerun.py bridge-01 ...        only the named ones

Every study runs as its published code, on a copy in a temporary folder. Only the reader is replaced: instead of
calling the trained model, the code gets the reading that the model gave on the day. The new results must equal the
published ones. The studies import the application code of this repository, so a failure can also mean that this
code has changed since. Python 3.10 or later, no other package, no model, no network.

The exit code is 1 if any result differs.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
# Name of the study folder during the run. Some paths in the code depend on it.
FOLDER = {"induce-01": "induce01", "live-fact-01": "livefact01", "bridge-01": "bridge01", "transfer-01": "transfer01"}
PLACEHOLDERS = {"<PYTHON>": sys.executable, "<WORK>": None}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


class Study:
    def __init__(self, name, temp):
        self.name, self.results, self.folder = name, HERE / name / "results", Path(temp) / FOLDER[name]
        shutil.copytree(HERE / name, self.folder, ignore=shutil.ignore_patterns("results", "__pycache__"))
        for script in self.folder.glob("*.py"):
            text = script.read_text(encoding="utf-8")
            for mark, value in PLACEHOLDERS.items():
                text = text.replace(mark, value or str(temp))
            script.write_text(text, encoding="utf-8", newline="\n")
        self.env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1",
                        PYTHONPATH=os.pathsep.join([str(REPO), str(REPO / "tests" / "unit")]))
        self.bad = 0

    def give(self, name):
        source = self.results / name
        (shutil.copytree if source.is_dir() else shutil.copy)(source, self.folder / name)

    def run(self, *command):
        done = subprocess.run([sys.executable, "-B", *command], cwd=self.folder, env=self.env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
        if done.returncode:
            self.bad += 1
            print(f"  FAIL {self.name}: {' '.join(command)} ended with code {done.returncode}\n{done.stderr[-1500:]}")

    def compare(self, *names):
        for name in names:
            new = self.folder / name
            same = new.exists() and load(new) == load(self.results / name)
            self.bad += not same
            print(f"  {'ok  ' if same else 'FAIL'} {self.name}: {name}", flush=True)


def induce(s):
    s.give("readings.json")
    for step in ("runs", "withdraw", "restart"):
        s.run("run.py", step)
    s.compare("runs.json")


def live_fact(s):
    shutil.copy(HERE / "induce-01" / "results" / "readings.json", s.folder)
    s.run("drive.py")
    s.compare("previews.json", "result.json")


def bridge(s):
    s.give("raw")
    s.run("bridge.py", "score")
    s.compare("out.json")


def transfer(s):
    stored = {}
    for pair, a, b in (("pair1", 22201, 22202), ("pair2", 22202, 22201)):
        stored[f"{a}/a-w1"] = load(s.results / pair / "A" / "reading.json")
        stored.update({f"{b}/b-{case}": r for case, r in load(s.results / pair / "B" / "readings.json").items()})
    (s.folder / "stored.json").write_text(json.dumps(stored), encoding="utf-8")
    with (s.folder / "common.py").open("a", encoding="utf-8") as script:
        script.write('\ndef read(seed, name, source): return J(W / "stored.json")[f"{seed}/{name}"]\n')
    s.run("drive.py", "forward")
    s.run("drive.py", "backward")
    s.compare(*sorted(f.relative_to(s.results).as_posix() for f in s.results.rglob("*.json")))


STEPS = {"induce-01": induce, "live-fact-01": live_fact, "bridge-01": bridge, "transfer-01": transfer}


def main():
    names = sys.argv[1:] or list(STEPS)
    if set(names) - set(STEPS):
        raise SystemExit(__doc__)
    bad = 0
    with tempfile.TemporaryDirectory() as temp:
        for name in names:
            print(name, flush=True)
            study = Study(name, temp)
            STEPS[name](study)
            bad += study.bad
    print("ALL EQUAL" if not bad else f"{bad} PROBLEMS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
