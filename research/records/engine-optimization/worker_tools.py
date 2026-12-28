"""Start the private worker the way core/orchestration/reader.py starts it."""
import json
import os
import shutil
import subprocess
from pathlib import Path

from common import A3, HOME_V2, PYTHON


def make_home(folder, library, commit, profile="REFERENCE", **changes):
    """A temporary copy of ergt-home-v2 with its marked values filled in. profile=None leaves the key out."""
    folder = Path(folder)
    folder.mkdir(parents=True)
    shutil.copy2(HOME_V2 / "ergt_reader.py", folder)
    config = json.loads((HOME_V2 / "config.json").read_text(encoding="utf-8"))
    config.update(library=str(library).replace("\\", "/"), commit=commit, profile=profile, **changes)
    if profile is None:
        del config["profile"]
    (folder / "config.json").write_text(json.dumps(config, indent=1), encoding="utf-8")
    return folder


def request(task, text, source="bench", context=None):
    return {"schema": "novoxpert.reader.request/1", "task": task, "context": context or {}, "accept_readers": None,
            "region": {"source": source, "text": text, "start": 0, "end": len(text)}}


def for_problem(problem):
    context = {} if problem["task"] == A3 else {"genders": problem["genders"], "question": problem["question"]}
    return request(problem["task"], problem["text"], problem["id"], context)


def ask(home, problem, timeout=300):
    """The decoded answer. `problem` is a panel problem or a complete request."""
    body = problem if "schema" in problem else for_problem(problem)
    env = {k: v for k, v in os.environ.items() if k.upper() in {"SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATH", "LANG"}}
    done = subprocess.run([PYTHON, "-I", "-B", str(Path(home) / "ergt_reader.py")], input=json.dumps(body).encode(),
                          capture_output=True, timeout=timeout, cwd=str(home), env=env)
    if done.returncode:
        raise RuntimeError(done.stderr.decode(errors="replace")[-3000:])
    return json.loads(done.stdout)
