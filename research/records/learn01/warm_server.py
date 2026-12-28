"""One longer-lived worker: runs the unchanged main() of the reader home for each request.

  python -I -B warm_server.py HOME BOX

The only difference from one process per story is that a loaded checkpoint is kept. The revision
check, the checkpoint digest and the reading itself run again for every request. read.py refuses to
use this worker for the panels until it gave the same readings as single processes on five stories.
"""
import importlib.util, io, json, os, sys, time, traceback
from pathlib import Path

home, box = Path(sys.argv[1]), Path(sys.argv[2])
sys.argv = [str(home / "ergt_reader.py")]
spec = importlib.util.spec_from_file_location("ergt_reader_home", home / "ergt_reader.py")
worker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(worker)
config = json.loads((home / "config.json").read_text(encoding="utf-8"))
if "library" in config:                      # A stub home has none.
    os.environ["ERGT_HOME"] = config["ergt_home"]
    sys.path.insert(0, str(Path(config["library"]) / "src"))
    from ergt.nt3.reader import NT3Reader
    load, kept = NT3Reader.from_checkpoint, {}
    NT3Reader.from_checkpoint = staticmethod(lambda path: kept[path] if path in kept else kept.setdefault(path, load(path)))
path, real_in, real_out = list(sys.path), sys.stdin, sys.stdout
(box / "ready").write_text("ready")
last = time.time()
while not (box / "stop").exists() and time.time() - last < 300:
    for ask in sorted(box.glob("*.ask")):
        last = time.time()
        sys.stdin, sys.stdout = io.TextIOWrapper(io.BytesIO(ask.read_bytes()), encoding="utf-8"), io.StringIO()
        try:
            worker.main()
            answer = sys.stdout.getvalue().encode("utf-8")
        except Exception:                    # No reply: the client fails and nothing is invented.
            answer = None
            traceback.print_exc()
        finally:
            sys.stdin, sys.stdout, sys.path[:] = real_in, real_out, path
        ask.unlink()
        if answer is not None:
            part = ask.with_suffix(".part2")
            part.write_bytes(answer)
            os.replace(part, ask.with_suffix(".reply"))
    time.sleep(0.01)
(box / "closed").write_text("closed")
