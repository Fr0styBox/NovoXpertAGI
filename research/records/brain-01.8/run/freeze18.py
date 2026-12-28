from common18 import *
import subprocess
FILES = ["PLAN-18.md", "clock.py", *("run/" + p.name for p in sorted(HERE.glob("*.py"))), *("kit/" + p.relative_to(BASE / "kit").as_posix() for p in sorted((BASE / "kit").rglob("*")) if p.is_file())]
OUT = {"reader wrapper": "<WORK>/brain01/run/fg.py", "link evidence": "<WORK>/brain012/kit/trace_reader.py", "proof tracer": "<WORK>/brain012/kit/trace_nt3.py", "gate": "<WORK>/brain014/kit4/bridge.py", "first question": "<WORK>/brain016/kit/routing.py", "store": "<WORK>/brain015/store/core/orchestration/world.py", "return 01.7": "<LOCAL>/NovoXpertAGI-Brain-01-7-Return.zip", "rule logic of 01.7": "<WORK>/brain017/kit/diagnosis.py"}
git = lambda *a: subprocess.run(["git", "-C", "<WORK>/brain015/store", *a], stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip()
now = dict(files={n: [sha(BASE / n), (BASE / n).stat().st_size] for n in FILES}, outside={n: [sha(p), Path(p).stat().st_size] for n, p in OUT.items()}, store=git("rev-parse", "HEAD"), store_clean=not git("status", "--porcelain"))
import fg
now["engine"] = fg.commit()
F = HERE / "FROZEN.json"
if F.exists():
    was = load(F)
    diff = [n for part in ("files", "outside") for n in {**now[part], **was[part]} if now[part].get(n) != was[part].get(n)] + [k for k in ("store", "store_clean", "engine") if now[k] != was[k]]
    save(HERE / "FROZEN-CHECK.json", dict(changed=diff, compared=len(now["files"]) + len(now["outside"]) + 3, at=time.strftime("%Y-%m-%dT%H:%M:%S")))
    print("changed:", diff)
else:
    save(F, dict(now, panel_exists=(HERE / "items.json").exists(), at=time.strftime("%Y-%m-%dT%H:%M:%S")))
    print("frozen", sha(F), now["store"], "clean", now["store_clean"], "panel exists", (HERE / "items.json").exists())
