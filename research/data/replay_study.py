"""Recomputes a whole study from its readings, with the code that ran, and compares every result with the published data.

    python replay_study.py brain-01.7                       about 1 to 2 minutes
    python replay_study.py brain-01.8                       about 5 minutes
    python replay_study.py brain-01.8 --store               also the real store with restarts (01.7 and 01.8)
    python replay_study.py brain-01.9 --tables-only         totals, intervals and decision from the answer tables, about 2 minutes; needs no release file
    python replay_study.py brain-01.9 --main --assets DIR   the primary route from the readings; needs two release files
    python replay_study.py brain-01.9 --assets DIR          all four routes; needs three release files, about half an hour with 4 processes

Other options are handed to the study's own code/replay.py (--no-fixtures, --store, --parts N).
Python 3.10 or later, standard library only, no network, no model. The data here are compressed, so this script first restores
the original layout in a temporary folder and runs there. Nothing in this folder is changed. It ends with ALL EQUAL or names the difference.
"""
import argparse
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIES = ("brain-01.7", "brain-01.8", "brain-01.9")
# Release files of Brain 01.9: name, SHA-256 of the .gz file. See RELEASE-ASSETS.md.
PANELS = {
    "21101": ("brain-01.9-panel-21101.jsonl.gz", "1d41e22d8867bd1a1ee6cd95c880df1de20419b7f8fd11c237f85634e7ab707b"),
    "22307": ("brain-01.9-panel-22307.jsonl.gz", "4aaa8f789a76767d34b56f58f95235c748b2f8266b85e3b42aafb730ae166865"),
    "23509": ("brain-01.9-panel-23509.jsonl.gz", "175e8d3d91f833558a3294992f6081d1918016942a400b85c152ef5a8eeb60eb"),
}


def unpack(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(source, "rb") as a, open(target, "wb") as b:
        shutil.copyfileobj(a, b)


def restore(study, target):
    for part in ("code", "data"):
        for p in (HERE / study / part).rglob("*"):
            if p.is_dir() or "__pycache__" in p.parts:
                continue
            q = target / p.relative_to(HERE / study)
            if p.suffix == ".gz":
                unpack(p, q.with_suffix(""))
            else:
                q.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, q)


def panels(folder, wanted, target):
    missing = []
    for reader in wanted:
        name, digest = PANELS[reader]
        p = folder / name if folder else None
        if p is None or not p.is_file():
            missing.append(name)
            continue
        with open(p, "rb") as h:
            if hashlib.file_digest(h, "sha256").hexdigest() != digest if sys.version_info >= (3, 11) else hashlib.sha256(h.read()).hexdigest() != digest:
                raise SystemExit(f"{name} is damaged or another version: its SHA-256 differs from RELEASE-ASSETS.md")
        unpack(p, target / "data" / f"panel-{reader}.jsonl")
    if missing:
        raise SystemExit("This replay needs these files, which are too large for the repository:\n  " + "\n  ".join(missing)
                         + "\nDownload them from the release named in RELEASE-ASSETS.md and pass their folder with --assets DIR."
                         + "\nWithout them you can run: python replay_study.py brain-01.9 --tables-only")


def tables_only(target):
    """Runs the study's own metrics on the published answer tables and histories, and compares metrics and decision."""
    data, work, code = target / "data", target / "work", target / "code"
    work.mkdir()
    for p in [data / "episodes.json", *data.glob("tables-21101.*.jsonl"), *data.glob("histories-21101-B.*.jsonl")]:
        shutil.copyfile(p, work / p.name)
    env = dict(os.environ, B19_DATA=str(data), PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    subprocess.run([sys.executable, "-B", "metrics19.py", str(work), str(data / "evaluator"), "21101-B"], cwd=code, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, check=True)
    sys.dont_write_bytecode = True
    sys.argv = sys.argv[:1]
    sys.path.insert(0, str(code))
    import replay
    load = lambda p: replay.raw(json.loads(p.read_text(encoding="utf-8")))
    result = {"metrics of the primary route": replay.same(load(work / "metrics.json")["21101-B"], load(data / "metrics.json")["21101-B"]),
              "decision": replay.same(load(work / "decision.json"), load(data / "decision.json"))}
    print(json.dumps(result, indent=1))
    print("ALL EQUAL" if all(result.values()) else "DIFFERENCES FOUND")
    return 0 if all(result.values()) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("study", choices=STUDIES)
    parser.add_argument("--assets", type=Path, help="folder with the release files of Brain 01.9")
    parser.add_argument("--tables-only", action="store_true", help="Brain 01.9 only")
    args, rest = parser.parse_known_args()
    if args.tables_only and args.study != "brain-01.9":
        parser.error("--tables-only exists for brain-01.9 only")
    target = Path(tempfile.mkdtemp(prefix="replay-"))
    try:
        if args.study == "brain-01.9" and not args.tables_only:
            panels(args.assets, ("21101", "23509") if "--main" in rest else tuple(PANELS), target)
        restore(args.study, target)
        if args.tables_only:
            return tables_only(target)
        return subprocess.run([sys.executable, "-B", "replay.py", *rest], cwd=target / "code", stdin=subprocess.DEVNULL).returncode
    finally:
        shutil.rmtree(target, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
