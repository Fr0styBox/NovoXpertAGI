"""Checks of ergt-home-v2 against a local clone of ERGT-Core-dev in a temporary folder.

    python check_worker.py            refusals and the application's response check; loads no model
    python check_worker.py --read     also one A3 and one kinship reading per profile, against today's home
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from common import A3, APPLICATION, CONFIG, DEV, HOME_V1, HOME_V2, NT3, frozen, require_free_machine
from worker_tools import ask, for_problem, make_home, request


def git(folder, *args):
    return subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True, text=True).stdout.strip()


def main():
    results, reading = {}, "--read" in sys.argv

    def check(name, got, want):
        results[name] = got if got == want else {"FAILED": got, "wanted": want}

    sys.path.insert(0, str(APPLICATION))
    from core.orchestration.reader import Region, check_response
    problems = {p["id"]: p for p in frozen("panel.json")["problems"]}
    a3, story = problems["corridor-4-action"], problems["story-01"]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporary:
        base = Path(temporary)
        subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(DEV), str(base / "clean")], check=True)
        head = git(base / "clean", "rev-parse", "HEAD")

        def answer(name, body, library=base / "clean", commit=head, profile="REFERENCE", **changes):
            got = ask(make_home(base / name, library, commit, profile, **changes), body)
            return got

        def brief(got):
            return [got["status"], got["reason"]]

        unset = json.loads((HOME_V2 / "config.json").read_text(encoding="utf-8"))
        if unset["commit"].startswith("FILL_IN"):
            check("marked values not filled in", brief(ask(HOME_V2, a3)), ["unavailable", "library_revision_mismatch"])
        check("wrong commit", brief(answer("commit", a3, commit="0" * 40)), ["unavailable", "library_revision_mismatch"])
        check("today's commit", brief(answer("old", a3, commit=CONFIG["commit"])), ["unavailable", "library_revision_mismatch"])
        subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(DEV), str(base / "dirty")], check=True)
        (base / "dirty/extra.txt").write_text("x")
        check("dirty tree", brief(answer("untracked", a3, library=base / "dirty")), ["unavailable", "library_revision_mismatch"])
        other = {t: {**c, "sha256": "0" * 64} for t, c in CONFIG["checkpoints"].items()}
        check("checkpoint digest", brief(answer("digest", a3, checkpoints=other)), ["unavailable", "checkpoint_digest_mismatch"])
        gone = {t: {**c, "path": str(base / "none.pt")} for t, c in CONFIG["checkpoints"].items()}
        check("checkpoint missing", brief(answer("missing", a3, checkpoints=gone)), ["unavailable", "checkpoint_missing"])
        check("code task", brief(answer("task", request("python_duplicate_filter", "x"))), ["unsupported_task", "no_ergt_reader_for_this_task"])
        check("bad request", brief(answer("shape", {"schema": "x"})), ["invalid_request", "request_shape"])

        # The application's own validator, with extra keys in `reader` and a wrong schema as control.
        region = Region("s", "a b", "t")
        extra = {"schema": "novoxpert.reader.response/1", "status": "proposed", "reason": "r",
                 "reader": {"version": "v", "fingerprint": "f", "profile": {"used": "REFERENCE"}, "decision": {"answer": "abstain"}},
                 "reading": {"source": "s", "bindings": [], "alternatives": [], "unresolved": []}}
        check("application accepts extra reader keys", check_response(extra, region).status, "proposed")
        check("application refuses extra reading keys", check_response(
            {**extra, "reading": {**extra["reading"], "profile": {}}}, region).status, "unavailable")

        if reading:
            require_free_machine()
            check("unknown profile", brief(answer("unknown", a3, profile="FAST")), ["unavailable", "unknown_profile"])
            check("text that is not A3", brief(answer("code", request(A3, "def f ( x ) : return x"), profile="OPTIMIZED")),
                  ["unsupported_task", "input_refused"])
            broken = for_problem(story)
            del broken["context"]["question"]
            check("story without a question", brief(answer("fields", broken, profile="OPTIMIZED")), ["invalid_request", "context_fields"])
            for problem in (a3, story):
                before = ask(HOME_V1, problem)
                check(f"{problem['id']} today", before["status"], "proposed")
                for profile in (None, "OPTIMIZED"):
                    after, tag = answer(f"{problem['task']}-{profile}", problem, profile=profile), f"{problem['id']} {profile}"
                    check(f"{tag} reading equals today's", after["reading"] == before["reading"], True)
                    record = after["reader"]["profile"]
                    want = "OPTIMIZED" if profile and problem["task"] == A3 else "REFERENCE"
                    check(f"{tag} used", record["used"], want)
                    results[f"{tag} profile record"], results[f"{tag} decision"] = record, after["reader"].get("decision")
                    accepted = check_response(after, Region(problem["id"], problem["text"], problem["task"]))
                    check(f"{tag} accepted by the application", [accepted.provider, accepted.status], ["ergt", "proposed"])
        check("clone still clean", git(base / "clean", "status", "--porcelain"), "")
    results["worker_sha256"] = hashlib.sha256((HOME_V2 / "ergt_reader.py").read_bytes()).hexdigest()
    print(json.dumps(results, indent=1))
    return int("FAILED" in json.dumps(results))


if __name__ == "__main__":
    sys.exit(main())
