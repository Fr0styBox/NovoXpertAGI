"""After the result. The teacher stub of store17.py was created but nothing could reach it, so its zero proved little. Here the asking process itself is locked in:
an audit hook refuses and counts every attempt to open a sealed file, a lock, a receipt list or a result, to use the network or to start a program. Same databases, same code."""
import sys, json
sys.path[:0] = ["<WORK>/brain017/run"]
import store17 as s
from common17 import *
F = HERE
asks, cases, jobs = load(F / "asks.json"), load(F / "cases.json"), load(F / "outcome.json")
want = {k: jobs[k] for k in ("ask_withdrawn", "ask_control")}
del jobs
refused, OK = [], ("world", "control")
def hook(event, args):
    if event == "open":
        p = str(args[0]).replace("\\", "/")
        if "/sealed" in p or p.endswith((".json", ".jsonl")):
            refused.append(p.rsplit("/", 1)[-1]); raise PermissionError("the teacher is disconnected")
    elif event.startswith(("socket.", "subprocess.", "os.system")):
        refused.append(event); raise PermissionError("the teacher is disconnected")
sys.addaudithook(hook)
got = {k: {n: s.ask(F / d / (n + ".sqlite3"), dict(j, cases=cases[j["episode"]])) for n, j in asks.items()} for k, d in (("ask_withdrawn", "world"), ("ask_control", "control"))}
attempts = len(refused)
import socket
control = 0
for f in (lambda: open(BASE / "sealed/answers.json"), lambda: open(F / "jobs.json"), lambda: socket.socket(), lambda: __import__("subprocess").run(["cmd"])):
    try: f()
    except PermissionError: control += 1
same = {k: sum(json.loads(json.dumps(got[k][n]))[x] == want[k][n][x] for n in got[k] for x in ("experimental", "committed", "rules")) for k in got}
print(json.dumps(dict(asking_processes_locked_in=1, attempts_while_answering=attempts, deliberate_attempts_refused=[control, 4], answers_equal={k: [v, 3 * len(got[k])] for k, v in same.items()}, answers=sum(len(x["experimental"]) for k in got.values() for x in k.values()))))
