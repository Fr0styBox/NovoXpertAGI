"""Shared by the measuring scripts: locations, frozen files, engines, output digests."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEV = ROOT / "ERGT-Core-dev"
PINNED = Path("<WORK>/nx-integration/ergt-snapshot")            # what the application runs today (2a1b6fc)
ORIGINAL = Path("<LOCAL>/agent-a/source_copy")                  # later research code, the 10-of-10 reference
STUDY = HERE / "study_core"                           # locked core of the study archive
TILING = HERE / "builds" / "tiling"                             # written by make_tiling_build.py
HOME_V1, HOME_V2 = Path("<WORK>/nx-integration/ergt-home"), ROOT / "ergt-home-v2"
APPLICATION = Path("<WORK>/nx-integration/NovoXpertAGI")
LOCK = Path("<LOCAL>/COMPUTE.lock")
PYTHON = "<PYTHON>"
CONFIG = json.loads((HOME_V1 / "config.json").read_text(encoding="utf-8"))
NEIGHBOUR = Path("<ERGT_STUDY>/revision/results/p1_action_recipe/r1_cosine_tail/seed_21101/checkpoint.pt")
A3, NT3 = "a3_problem_text", "kinship_text"

# arm -> (source tree, profile given to ergt.profiles or None, pair tiling on)
ARMS = {
    "study": (PINNED / "src", None, False),        # pinned reader shell around the study model
    "research": (ORIGINAL, None, False),
    "pinned": (PINNED / "src", None, False),
    "reference": (DEV / "src", "REFERENCE", False),
    "optimized": (DEV / "src", "OPTIMIZED", False),
    "tiling": (TILING / "src", "REFERENCE", True),
    "tiling_optimized": (TILING / "src", "OPTIMIZED", True),
}


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode("utf-8")).hexdigest()


def frozen(name):
    """Load panel.json or tolerance.json; refuse it if it changed after freezing."""
    data = (HERE / name).read_bytes()
    if sha(data) != json.loads((HERE / "FROZEN.json").read_text(encoding="utf-8"))[name]:
        sys.exit(f"{name} changed after it was frozen")
    return json.loads(data)


def require_free_machine():
    # The queue that started this script may itself hold the lock; it then passes its marker's name.
    mine = os.environ.get("NX_LOCK_MARKER")
    if mine and [p.name for p in LOCK.glob("*")] == [mine]:
        return
    if LOCK.exists():
        sys.exit(f"{LOCK} exists: another run is using the machine; nothing was run")


def tree_digest(folder):
    """One digest of all Python and JSON sources of an engine, stored with every result."""
    folder, h = Path(folder), hashlib.sha256()
    for path in sorted(p for p in folder.rglob("*") if p.suffix in (".py", ".json") and p.is_file()
                       and not {"__pycache__", "a3_seeds", "results", "data"} & set(p.relative_to(folder).parts)):
        h.update(f"{path.relative_to(folder).as_posix()}\0{sha(path.read_bytes())}\n".encode())
    return h.hexdigest()


def arm_digest(arm):
    digest = tree_digest(ARMS[arm][0])
    return sha(digest + tree_digest(STUDY)) if arm == "study" else digest


def child(script, *args, timeout=900):
    """Run one of these scripts in a fresh process and return the JSON of its last output line."""
    require_free_machine()
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "ERGT_HOME": CONFIG["ergt_home"]}
    done = subprocess.run([PYTHON, "-B", str(HERE / script), *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8", timeout=timeout, env=env, stdin=subprocess.DEVNULL)
    if done.returncode:
        raise RuntimeError(f"{script} {args} failed:\n{done.stderr[-3000:]}")
    return json.loads(done.stdout.strip().splitlines()[-1])


def flat(out, prefix=""):
    """Every value a model returned, with nested dictionaries (the NT3 state) opened."""
    result = {}
    for key, value in out.items():
        if isinstance(value, dict):
            result.update(flat(value, f"{prefix}{key}."))
        else:
            result[prefix + str(key)] = value
    return result


def digest(value):
    import torch
    if torch.is_tensor(value):
        return f"{value.dtype}|{tuple(value.shape)}|{sha(value.cpu().numpy().tobytes())}"
    return f"{type(value).__name__}|{value!r}"


def alternating(arms, rounds):
    """(is it kept, arm). Round 0 is the warm-up. Every round starts with the next arm; each full cycle reverses."""
    for turn in range(rounds + 1):
        order = arms if (turn // len(arms)) % 2 == 0 else arms[::-1]
        shift = turn % len(arms)
        for arm in order[shift:] + order[:shift]:
            yield turn > 0, arm


def problem_args(problem):
    if problem["task"] == A3:
        return (problem["text"],)
    return problem["text"], problem["genders"], tuple(problem["question"]), problem["id"]


class Engine:
    """One arm. `read` goes through the ordinary read call; a forward hook on the model collects the outputs."""

    def __init__(self, arm, threads, weights="served"):
        self.arm, self.weights, (source, self.profile, self.tiled) = arm, weights, ARMS[arm]
        if not source.is_dir():
            sys.exit(f"{source} is missing" + ("; run make_tiling_build.py" if self.tiled else ""))
        os.environ["ERGT_HOME"] = CONFIG["ergt_home"]
        sys.path[:0] = ([str(source), str(source / "ergt_runtime"), str(source / "natural_text_nt3")]
                        if arm == "research" else [str(source)])
        import torch
        torch.set_num_threads(threads)
        self.torch, self.readers, self.last, self.forwards, self.sessions = torch, {}, None, 0, {}

    def reader(self, task):
        if task not in self.readers:
            entry = CONFIG["checkpoints"][task]
            if sha(Path(entry["path"]).read_bytes()) != entry["sha256"]:
                sys.exit("checkpoint digest mismatch")
            path = entry["path"]
            if self.arm == "research":
                if self.weights != "served":
                    sys.exit("the research arm runs the served weights only")
                from research_side import ResearchReader
                reader = ResearchReader(task, path)
            else:
                import ergt
                if ARMS[self.arm][0].resolve() not in Path(ergt.__file__).resolve().parents:
                    sys.exit(f"wrong module location: {ergt.__file__}")
                if task == NT3:
                    if self.arm == "study" or self.weights != "served":
                        sys.exit("not comparable: the study core has no kinship reader")
                    from ergt.nt3.reader import NT3Reader
                    reader = NT3Reader.from_checkpoint(path)
                else:
                    from ergt.a3.reader import A3Reader
                    reader = A3Reader.from_checkpoint(NEIGHBOUR if self.weights == "neighbour" else path)
                    if self.weights == "study_config":
                        from study_side import study_shape
                        study_shape(reader)
                    if self.arm == "study":
                        from study_side import use_study_core
                        use_study_core(reader)
            reader.model.register_forward_hook(self._keep)
            self.readers[task] = reader
        return self.readers[task]

    def _keep(self, module, args, output):
        self.last, self.forwards = output, self.forwards + 1

    def session(self, task, reader):
        from ergt.core.focus_runtime import Session
        if task not in self.sessions:
            self.sessions[task] = Session("lean", reader.model, "bench")
        return self.sessions[task]

    def read(self, task, args, profile=None):
        """(record, extra). Extra has the profile record and, for the tiled arms, the tile counters."""
        reader, extra, profile = self.reader(task), {}, profile or self.profile
        self.last, self.forwards = None, 0

        def once():
            if profile is None:
                reading = reader.read(*args)
                return reading if isinstance(reading, dict) else reading.to_dict()
            from ergt import profiles
            record, extra["profile"] = profiles.read(reader, task, args, profile)
            return record

        if not self.tiled:
            return once(), extra
        session = self.session(task, reader)
        with self.torch.inference_mode(), session.request():
            record = once()
            extra["pair_sites"] = sorted(session.current_sites)
        extra["tiles"] = {k: session.count[k] for k in ("tile_calls", "lean_returns", "reused_blocks")}
        return record, extra
