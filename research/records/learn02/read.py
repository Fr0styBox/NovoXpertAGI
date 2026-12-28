"""Read every story once with every NT3 reader on one path, the study's own. Needs torch. Inference only.

  python -B read.py smoke --root STUBPANEL      before the freeze: one checkpoint of each reader, three stub stories
  python -B read.py check                       is this path the application's path? (served checkpoint)
  python -B read.py all [--seconds 90]          restartable, repeat until "left 0"
  python -B read.py status

Every checkpoint gets one story at a time, the same story object and two threads. Its digest must be the
one that the study locked. Only relations are kept. arm_a_s1 has no relation output and is not read.
"""
import argparse, sys, time
from common import *

LOCK = "protocol/FINAL_LOCK.json"


def study():
    import torch
    sys.path.insert(0, str(NT3))
    from ergt_text import data, kinship, model
    torch.set_num_threads(2)
    return torch, data, kinship, model


class Reader:
    def __init__(self, tag):
        self.torch, self.data, self.kinship, model = study()
        name, seed = tag.rsplit("-", 1)
        folder = f"results/final/{name}/seed_{seed}"
        path = NT3 / folder / "checkpoint.pt"
        if sha(path) != load(NT3 / LOCK)["checkpoint_sha256"][folder]:
            raise SystemExit("Not the checkpoint that the study locked: " + folder)
        state = self.torch.load(path, map_location="cpu", weights_only=True)      # as evaluate.load_run does
        if (state["model_name"], state["seed"]) != (name, int(seed)):
            raise SystemExit("The checkpoint names another model: " + tag)
        self.words = self.data.Vocabulary(state["vocabulary"][len(self.data.SPECIALS):])
        self.model = model.build_model(name, len(self.words), symbols=self.words.symbols, **state["options"])
        self.model.load_state_dict(state["model"])
        self.model.eval().requires_grad_(False)

    def read(self, item):
        """[[head, relation, tail]] in the reader's own order: the best class of each ordered pair of persons."""
        data, names = self.data, tuple(item["genders"])
        tokens, at, who = [], [], []
        for raw in data.TOKEN_PATTERN.findall(item["text"]):
            if raw.startswith("["):
                at.append(len(tokens))
                who.append(names.index(raw[1:-1]))
            tokens.append(raw if raw.startswith("[") else raw.lower())
        # The label slots of the batch format get no gold: no edges and a constant target.
        story = data.Story(story_id=item["id"], hops=0, tokens=tuple(tokens), names=names, genders=tuple(item["genders"].values()),
                           mention_positions=tuple(at), mention_entities=tuple(who), edges=(),
                           query=tuple(names.index(q) for q in item["question"]), target=self.kinship.WORDS[0])
        with self.torch.inference_mode():
            out = self.model(data.collate([story], self.words, append_query=self.model.append_query))
        best = out["pair_logits"][0].argmax(-1)
        return [[names[a], self.kinship.WORDS[int(best[a, b]) - 1], names[b]]
                for a in range(len(names)) for b in range(len(names)) if a != b and int(best[a, b])]


class Stub:
    """Knows the gold relations and spoils one step of the chain in some stories. Proves nothing about a reader.

    The shares are the errors that the study reports for each checkpoint on distractor stories of four steps
    (results/final/*/eval/t3), so a stub run shows what this design would make of errors of that size.
    arm_a_s3 has no such number, because its answers do not come from its relations; 0.08 is invented.
    """
    WRONG = {"ergt_identity": (.045, .065, .08, .08), "ergt_identity_noedge": (.13, .115, .17, .225),
             "ergt": (.03, .04, .02, .025), "arm_b": (.17, .125, .13, .155), "arm_a_s3": (.08, .08, .08, .08)}

    def __init__(self, tag, root):
        reader, seed = tag.rsplit("-", 1)
        self.tag, self.gold = tag, load(Path(root) / "data/gold.json")
        self.share = 0 if load(Path(root) / "data/manifest.json")["stub"] == "perfect" else self.WRONG[reader][SEEDS.index(int(seed))]

    def read(self, item):
        import random
        rng, edges = random.Random(self.tag + item["id"]), [list(e) for e in self.gold[item["id"]]["edges"]]
        if rng.random() < self.share:
            n = rng.randrange(item["k"])                  # the first k relations are the chain
            if rng.random() < 0.5:
                del edges[n]
            else:
                edges[n][1] = rng.choice(("brother", "aunt", "son", "grandmother", "niece", "father"))
        return edges


def check(root, items):
    """The served checkpoint on this path, against the application: 60 stored readings of LEARN01, five new ones."""
    from applications.cli import v3
    reader, began, config = Reader(SERVED), time.time(), load(HOME / "config.json")["checkpoints"]["kinship_text"]
    if sha(NT3 / "results/final/ergt_identity/seed_21101/checkpoint.pt") != config["sha256"]:
        raise SystemExit("The application serves another checkpoint")
    triples = lambda r: sorted([b["head"], b["relation"], b["tail"]] for b in r["reading"]["bindings"])
    different, old = [], load(LEARN01 / "main/data/items.json")[:60]
    for item in old:
        if sorted(reader.read(item)) != triples(load(LEARN01 / f"main/readings/{item['id']}.json")):
            different.append("learn01/" + item["id"])
    mine = time.time() - began
    for item in items[:5]:
        r = v3.handle(dict(v=1, op="read", task="kinship_text", text=item["text"], source=item["id"], scope=SCOPE, timeout=180,
                           context=dict(genders=item["genders"], question=item["question"])),
                      environ={"NOVOX_ERGT_HOME": str(HOME), "NOVOX_ERGT_PYTHON": PY})
        if not r["usable"] or triples(r) != sorted(reader.read(item)):
            different.append(item["id"])
    save(Path(root) / "check.json", dict(identical=not different, different=different, stories=len(old) + 5, application=APP_COMMIT))
    print("identical" if not different else f"DIFFERENT {different}", len(old) + 5, "stories", f"{mine / max(1, len(old)):.2f} s per story on this path")
    return 1 if different else 0


def smoke(items):
    """Loads one checkpoint of each reader and reports its time. Only for a stub panel. Results are not kept."""
    for tag in TAGS[:len(READERS)]:
        reader = Reader(tag)
        reader.read(items[0])
        began = time.time()
        found = [len(reader.read(i)) for i in items[1:4]]
        print(tag, "relations", found, f"{(time.time() - began) / 3:.2f} s per story", flush=True)
    return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=("smoke", "check", "all", "status"))
    p.add_argument("--root", default=str(HERE / "main"))
    p.add_argument("--seconds", type=float, default=90)
    a = p.parse_args()
    root, manifest = Path(a.root).resolve(), check_frozen(a.root)
    items, stub = load(root / "data/items.json"), manifest["stub"]
    if a.command == "smoke":
        if not stub:
            raise SystemExit("Only for a stub panel")
        with lock("learn02 smoke"):
            return smoke(items)
    if a.command == "check":
        with lock("learn02 check"):
            return check(root, items)
    file = lambda tag: root / "readings" / (tag + ".json")
    have = {t: load(file(t)) if file(t).exists() else {} for t in TAGS}
    left = lambda: sum(len(items) - len(v) for v in have.values())
    print("left", left())
    if a.command == "status" or not left():
        return 0
    if not stub and not ((root / "check.json").exists() and load(root / "check.json")["identical"]):
        raise SystemExit("First show that this path is the application's path: read.py check")
    began = time.time()
    with lock("learn02 read", not stub):
        for tag in TAGS:                                  # Seed by seed, so a stop leaves whole sets of readers.
            todo = [i for i in items if i["id"] not in have[tag]]
            if not todo or time.time() - began > a.seconds:
                continue
            reader, start = Stub(tag, root) if stub else Reader(tag), time.time()
            for n, item in enumerate(todo):
                if time.time() - began > a.seconds:
                    break
                have[tag][item["id"]] = reader.read(item)
            save(file(tag), have[tag])
            print(tag, len(have[tag]), "of", len(items), f"{time.time() - start:.0f} s", flush=True)
    print("left", left())
    return 0


if __name__ == "__main__":
    sys.exit(main())
