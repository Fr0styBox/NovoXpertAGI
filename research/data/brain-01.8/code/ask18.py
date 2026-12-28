"""The asking process, guarded from its first line. python -B ask18.py FOLDER [WORLDS]
It may open Python source and library files, asks.json, cases.json and the databases of its folder. Everything else, the network and other programs are refused and counted.
It has the words, their inverses and the permitted partial table. It has no full table, no lock, no forecast, no reference and no reader."""
import sys, os
sys.dont_write_bytecode = True
FOLDER, WORLDS = os.path.abspath(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "world"
HERE = os.path.dirname(os.path.abspath(__file__))
PATHS = ["<local>/brain018/kit", "<local>/brain017/kit", "<local>/brain016/kit", "<local>/brain014/kit4", "<local>/brain012/kit"]
STORE = os.path.join(HERE, "store")
low = lambda p: os.path.normcase(os.path.abspath(os.fsdecode(p)))
DATA = {low(os.path.join(FOLDER, f)) for f in ("asks.json", "cases.json")}
BASES = low(os.path.join(FOLDER, WORLDS)) + os.sep
LIBRARY = tuple(low(p) + os.sep for p in {sys.prefix, sys.base_prefix, sys.exec_prefix})
CODE = tuple(low(p) + os.sep for p in [HERE, STORE, *PATHS])
refused = []


def guard(event, args):
    bad = event.startswith(("socket.", "subprocess.", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.startfile", "ctypes.dlopen", "urllib."))
    if event in ("open", "sqlite3.connect") and args and not isinstance(args[0], int):
        name = os.fsdecode(args[0])
        p = low(name)
        if event == "open":
            bad = not (p in DATA or p.startswith(LIBRARY) or p.startswith(CODE) and p.endswith((".py", ".pyc")))
        else:
            bad = not p.startswith(BASES)
    if bad:
        refused.append(event)
        raise PermissionError("not permitted while asking")


sys.addaudithook(guard)
sys.path[:0] = [HERE, os.path.join(HERE, "kit"), *PATHS]
import json
from core17 import Lang, settle
from disputes import OWNER, open_world, served
from readouts import Reader, Solver, Story
import mini_kin
SCOPE, OTHER = "kinship_text/brain018", "kinship_text/brain018-other"
at_start = len(refused)
probes = [lambda: open(os.path.join(FOLDER, "locked.json")), lambda: open(os.path.join(FOLDER, "tables.jsonl")), lambda: open(os.path.join(FOLDER, "jobs.json")), lambda: open(os.path.join(os.path.dirname(FOLDER), "sealed", "answers.json")), lambda: __import__("socket").socket(), lambda: __import__("subprocess").run([sys.executable, "-V"])]
stopped = 0
for f in probes:
    try:
        f()
    except PermissionError:
        stopped += 1
refused.clear()
load = lambda f: json.loads(open(os.path.join(FOLDER, f), encoding="utf-8").read())
asks, cases = load("asks.json"), load("cases.json")
V = asks["language"]
WORDS = {w: tuple(x) for w, x in V["words"].items()}
WORD_OF = {x: w for w, x in WORDS.items()}
L = Lang(WORDS, V["inverse"], WORD_OF, {}, [[tuple(k.split("+")) for k in s] for s in V["slots"]], mini_kin.make(WORDS, WORD_OF))
kept, desk = {}, {}


def answers(job, rules):
    """{readout: {sibling: answer}} for one set of served rules."""
    n = job["episode"]
    if n not in desk:
        rest = {tuple(k.split("+")): v for k, v in job["partial"].items()}
        desk[n] = {}
        for u, x in cases[n].items():
            s = Story([tuple(e) for e in x["edges"]], x["evidence"], tuple(x["query"]), x["sexes"], None, None, None)
            desk[n][u] = Reader(s, L.words, L.inverse), Solver(L, s, tuple(job["pair"]), rest)
    k = n, tuple(sorted(rules.items()))
    if k not in kept:
        got = {u: r.answers(lambda g: f(g, rules), ("A", "D"))[0] for u, (r, f) in desk[n].items()}
        kept[k] = {d: {u: x[d] for u, x in got.items()} for d in ("A", "D")}
    return kept[k]


out = {}
for name, job in asks["jobs"].items():
    with open_world(os.path.join(FOLDER, WORLDS, name + ".sqlite3"), STORE) as w:
        s, other = served(w, SCOPE, job, job["replace"]), served(w, OTHER, job, True)
    a, branches = answers(job, s["experimental"]), [answers(job, b) for b in s["committed_branches"]]
    out[name] = dict(rules=s["experimental"], stale=s["stale"], other_rules=other["experimental"], experimental=a, committed={d: {u: settle([b[d][u] for b in branches]) for u in a[d]} for d in a})
print(json.dumps(dict(jobs=out, refused_during_import=at_start, probes=[stopped, len(probes)], attempts_while_answering=len(refused), what=refused[:5], full_table_present=bool(L.rules))))
