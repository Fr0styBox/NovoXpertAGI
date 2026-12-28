"""Read every story once with the ERGT reader, through the application, and keep the readings.

  python -B read.py equal                          five stories: warm worker against one process per story
  python -B read.py all [--via warm|process] [--seconds 90]     restartable, repeat until "left 0"
  python -B read.py status

The application's own "read" request does the work. It starts the reader home, checks the answer and
stores the relations as unconfirmed proposals in readings.sqlite. Each result is also kept as JSON.
"""
import argparse, contextlib, os, shutil, subprocess, sys, time
from common import *


@contextlib.contextmanager
def warm_home(root, home, python):
    """A folder that the application accepts as a reader home, served by one worker."""
    folder = Path(root) / f"warm-{os.getpid()}"
    box = folder / "box"
    box.mkdir(parents=True)
    shutil.copyfile(HERE / "warm_client.py", folder / "ergt_reader.py")
    env = {k: v for k, v in os.environ.items() if k.upper() in {"SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATH", "LANG"}}
    with open(Path(root) / "warm.log", "ab") as log:
        server = subprocess.Popen([python, "-I", "-B", str(HERE / "warm_server.py"), str(home), str(box)],
                                  stdin=subprocess.DEVNULL, stdout=log, stderr=log, env=env, cwd=str(home))
        try:
            began = time.time()
            while not (box / "ready").exists():
                if server.poll() is not None or time.time() - began > 180:
                    raise SystemExit("The warm worker did not start. See warm.log")
                time.sleep(0.1)
            yield folder
        finally:
            (box / "stop").write_text("stop")
            try:
                server.wait(60)
            except subprocess.TimeoutExpired:
                server.kill()                 # Our own child, nothing else.
                server.wait()
            shutil.rmtree(folder, ignore_errors=True)


def one(item, home, world, python):
    from applications.cli import v3
    request = dict(v=1, op="read", task="kinship_text", text=item["text"], source=item["id"], scope=SCOPE, timeout=180,
                   context=dict(genders=item["genders"], question=item["question"]))
    if world:
        request["world"] = str(Path(world).absolute())
    return v3.handle(request, environ={"NOVOX_ERGT_HOME": str(home), "NOVOX_ERGT_PYTHON": python})


def expected_reader(home, stub):
    if stub:
        return "ergt-nt3/STUB"
    c = load(Path(home) / "config.json")
    return f"ergt-nt3/{c['commit'][:12]}/{c['checkpoints']['kinship_text']['sha256'][:12]}"


def equal(root, home, python, items):
    """The first story of each wording and length met in file order, five in all, the first one twice."""
    chosen = {}
    for item in items:
        chosen.setdefault((item["wording"], item["k"]), item)
    chosen = list(chosen.values())[:5]
    began = time.time()
    single = [one(i, home, None, python) for i in chosen]
    middle = time.time()
    with warm_home(root, home, python) as warm:
        kept = [one(i, warm, None, python) for i in chosen + chosen[:1]]
    ok = single + single[:1] == kept and all(r["usable"] for r in single)
    save(Path(root) / "equal.json", dict(identical=ok, stories=[i["id"] for i in chosen], reader=single[0].get("reader"),
         seconds_single=round(middle - began, 1), seconds_warm=round(time.time() - middle, 1), single=single, warm=kept))
    print("identical" if ok else "DIFFERENT: use --via process", f"single {middle - began:.0f} s, warm {time.time() - middle:.0f} s")
    return 0 if ok else 1


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=("equal", "all", "status"))
    p.add_argument("--root", default=str(HERE / "main"))
    p.add_argument("--home", default=str(HOME))
    p.add_argument("--python", default=PY)
    p.add_argument("--via", choices=("warm", "process"), default="warm")
    p.add_argument("--seconds", type=float, default=90)
    a = p.parse_args()
    root, manifest = Path(a.root).resolve(), check_frozen(a.root)
    if not manifest["stub"] and (Path(a.home) != HOME or a.python != PY):
        raise SystemExit("A real run uses the named reader home and interpreter")
    items = load(root / "data/items.json")
    if a.command == "equal":
        with lock("learn01 equal", not manifest["stub"]):
            return equal(root, a.home, a.python, items)
    folder, expect = root / "readings", expected_reader(a.home, manifest["stub"])
    left = [i for i in items if not (folder / (i["id"] + ".json")).exists()]
    print("read", len(items) - len(left), "left", len(left))
    if a.command == "status" or not left:
        return 0
    proof = load(root / "equal.json") if (root / "equal.json").exists() else {}
    if a.via == "warm" and not (proof.get("identical") and proof.get("reader") == expect):
        raise SystemExit("The warm worker is not proven on five stories. Run: read.py equal")
    failures, began = root / "failures.json", time.time()
    with lock("learn01 read", not manifest["stub"]):
        with (warm_home(root, a.home, a.python) if a.via == "warm" else contextlib.nullcontext(a.home)) as home:
            done = 0
            for item in left:
                if a.seconds and time.time() - began > a.seconds:
                    break
                result = one(item, home, root / "readings.sqlite", a.python)
                tries = load(failures) if failures.exists() else {}
                if not result["ok"]:            # Two attempts, then it stands as "no reading". Never replaced.
                    tries.setdefault(item["id"], []).append(result["reason"] if not result["usable"] else "not stored")
                    save(failures, tries)
                    print("no reading", item["id"], tries[item["id"]])
                    if len(tries[item["id"]]) < 2:
                        continue
                elif result["reader"] != expect:
                    raise SystemExit(f"Unexpected reader {result['reader']}")
                save(folder / (item["id"] + ".json"), dict(result, via=a.via))
                done += 1
    print("read now", done, "left", len(left) - done, f"{time.time() - began:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
