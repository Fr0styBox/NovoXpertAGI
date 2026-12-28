"""Shared paths and helpers. No torch. Everything outside this folder is read only."""
import csv, hashlib, importlib, json, os, sys, types
from pathlib import Path

sys.dont_write_bytecode = True
csv.field_size_limit(10 ** 9)
HERE = Path(__file__).resolve().parent
APP = Path("<WORK>/nx-publish/NovoXpertAGI-Research-clean")
APP_COMMIT = "703c157"
NT3 = Path("<NT3_HOME>")
HOME = Path("<WORK>/opt06/ergt-home-v2")
LEARN01 = Path("<WORK>/opt06/learn01")
LOCKDIR = Path("<WORK>/NovoXpertAGI-Lead/work/branch02")
SCOPE, OWNER = "kinship_text", "cli-owner"
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))


def nt3():
    """(kinship, generator) of the NT3 study, loaded without its torch-bound runtime module."""
    if "nt3_light" not in sys.modules:
        package = types.ModuleType("nt3_light")
        package.__path__ = [str(NT3 / "ergt_text")]
        runtime = types.ModuleType("nt3_light.runtime")
        runtime.PACKAGE_ROOT = NT3
        sys.modules.update({"nt3_light": package, "nt3_light.runtime": runtime})
    return importlib.import_module("nt3_light.kinship"), importlib.import_module("nt3_light.generator")


def rows_of(path):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path, value):
    """Atomic, so an interrupted step leaves either the old file or the new one."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_text(json.dumps(value, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(part, path)


PY = "<PYTHON>"   # has torch; used by the reader only
READERS = ("ergt_identity", "ergt_identity_noedge", "ergt", "arm_b", "arm_a_s3")
SEEDS = (21101, 22307, 23509, 24733)
TAGS = tuple(f"{r}-{s}" for s in SEEDS for r in READERS)
SERVED, GOLD = "ergt_identity-21101", "gold"
BASE_BY, CHECKER_BY, CONFIRM_BY = "training-table", "donor-family-record", "auto-accept-unchecked"
FROZEN = ("PREREG.md", "common.py", "prepare.py", "eliminate.py", "read.py", "learn.py", "journal.py", "score.py")


def app(op, world, **fields):
    """One request to the application, the same entry that the command line uses."""
    from applications.cli import v3
    return v3.handle({"v": 1, "op": op, "world": str(Path(world).absolute()), **fields})


def name(pair):
    return "+".join(pair)


class lock:
    """The shared compute lock, exactly as lock.py takes it. A stub run needs none."""
    def __init__(self, what, needed=True):
        self.cm = None
        if needed:
            if str(LOCKDIR) not in sys.path:
                sys.path.append(str(LOCKDIR))
            self.cm = importlib.import_module("lock").compute_lock(what)

    def __enter__(self):
        if self.cm:
            try:
                self.cm.__enter__()
            except FileExistsError:
                self.cm = None
                print("The machine is in use (<LOCAL>/COMPUTE.lock). Nothing was started.")
                raise SystemExit(3)

    def __exit__(self, *exc):
        return self.cm.__exit__(*exc) if self.cm else None


def check_frozen(root):
    """A real run needs the frozen design, unchanged data and the named application commit."""
    import subprocess
    mode = load(Path(root) / "data/manifest.json")
    for file, digest in mode["data"].items():
        if sha(Path(root) / "data" / file) != digest:
            raise SystemExit("Data changed since prepare: " + file)
    if mode["stub"]:
        return mode
    if not (HERE / "FROZEN.json").is_file():
        raise SystemExit("Freeze the design first: prepare.py freeze")
    frozen = load(HERE / "FROZEN.json")
    changed = [f for f, d in frozen["files"].items() if sha(HERE / f) != d]
    if changed or sha(Path(root) / "data/manifest.json") != frozen["manifest"]:
        raise SystemExit(f"Changed since the freeze: {changed or 'data manifest'}")
    git = lambda *a: subprocess.run(["git", "--no-optional-locks", "-C", str(APP), *a], capture_output=True, text=True).stdout
    if not git("rev-parse", "HEAD").startswith(APP_COMMIT) or git("status", "--porcelain").strip():
        raise SystemExit("The application is not at the clean commit " + APP_COMMIT)
    return mode
