"""Shared helpers of the Brain 01.1 harness. No torch. Everything outside <WORK>/brain01 is read only."""
import ast, csv, hashlib, importlib, json, os, random, re, sys, time, types
from pathlib import Path

sys.dont_write_bytecode = True
csv.field_size_limit(10 ** 9)
RUN = Path(__file__).resolve().parent
ROOT, BASE = Path("<WORK>/brain01"), RUN.parent          # BASE differs from ROOT only in a rehearsal
SEALED = BASE / "sealed"
NT3 = Path("<NT3_HOME>")
SPLIT = re.compile(r"(?<=[.!?])\s+")
CORPORA = ["data/nt3/train.csv", "data/nt3/validation.csv", *(f"data/nt3/panels/{p}.csv" for p in
           ("dev_t1", "dev_t4", "t1", "t2", "t3", "t4", "t5"))]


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


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_text(json.dumps(value, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(part, path)


def masked(text):
    """The sentences of a story, lower case, every name replaced."""
    text = re.sub(r"\[[^\]]+\]", "X", text.lower())
    return tuple(s.strip() for s in SPLIT.split(text) if s.strip())


def used_wordings():
    used = {masked(r["story"]) for c in CORPORA if (NT3 / c).exists() for r in rows_of(NT3 / c)}
    for p in ("learn01/main", "learn01/legacy", "learn02/main"):
        used |= {masked(i["text"]) for i in load(f"<WORK>/opt06/{p}/data/items.json")}
    return used


def resources():
    K, G = nt3()
    types_ = K.derive_type_rules(r["proof_state"] for r in rows_of(NT3 / "data/nt3/train.csv"))
    return K, G, types_, load(NT3 / "data/nt3/template_pools.json")["test"], load(NT3 / "data/nt3/names.json")


def gold(row, K):
    """Genders by name, gold relations in both directions as the reader is trained to give them, question."""
    people, genders = zip(*(x.split(":") for x in row["genders"].split(",")))
    edges = {}
    stated = list(zip(ast.literal_eval(row["story_edges"]), ast.literal_eval(row["edge_types"])))
    for (a, b), w in stated:
        edges[a, b] = K.normalise(w)
    for (a, b), w in stated:
        edges.setdefault((b, a), K.inverse_word(K.normalise(w), genders[a]))
    h, t = ast.literal_eval(row["query_edge"])
    return dict(zip(people, genders)), [[people[a], w, people[b]] for (a, b), w in edges.items()], [people[h], people[t]]


class ledger:
    """Wall seconds of every numerical step, against the 30 and 90 minute caps."""
    FILE = RUN / "LEDGER.jsonl"

    def __init__(self, what, cap="T"):
        self.what, self.cap = what, cap

    def __enter__(self):
        spent = self.spent()
        if (self.cap == "T" and spent["T"] > 30 * 60) or sum(spent.values()) > 90 * 60:
            raise SystemExit(f"Time cap reached: {spent}")
        self.t, self.c = time.time(), time.process_time()
        return self

    def __exit__(self, kind, *rest):
        row = dict(what=self.what, cap=self.cap, seconds=round(time.time() - self.t, 1), cpu=round(time.process_time() - self.c, 1), failed=kind is not None)
        with open(self.FILE, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(row) + "\n")

    @classmethod
    def spent(cls):
        out = {"T": 0, "F": 0, "dev": 0}
        if cls.FILE.exists():
            for line in cls.FILE.read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                out[r["cap"]] += r["seconds"]
        return out


def direct_generator(G, K):
    """The study's generator with paths drawn straight from a family, then tested by the study's own acceptance rule
    (a relation word exists and the typed solver gives it). Every accepted story uses a family of its own."""
    class Direct(G.Generator):
        def chain(self, length, tries=None):
            turn = 0
            while True:
                if turn % 40 == 0:
                    people = G.build_family(self.rng, generations=self.rng.choice((4, 5)))
                    graph = G.stated_graph(people)
                turn += 1
                node = self.rng.randrange(len(people))
                path = [node]
                while len(path) <= length and (free := [o for o, _ in graph[path[-1]] if o not in path]):
                    path.append(self.rng.choice(free))
                if len(path) != length + 1:
                    continue
                target = G.relation(people[path[0]], people[path[-1]])
                if target is None:
                    continue
                words = [G.relation(people[a], people[b]) for a, b in zip(path, path[1:])]
                edges = [(i, i + 1, w) for i, w in enumerate(words)]
                genders = [people[n].gender for n in path]
                full = edges + [(b, a, K.inverse_word(w, genders[a])) for a, b, w in edges]
                got = K.solve(full, 0, length, self.rules, max_rounds=2 * length + 8)
                if got["status"] == "answered" and got["answer"] == target:
                    return people, path, words, target
    return Direct


def where(name):
    """A frozen file: the copy beside this script when there is one, otherwise the shared one."""
    return BASE / name if (BASE / name).exists() else ROOT / name
