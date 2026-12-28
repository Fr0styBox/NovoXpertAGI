"""Read the LEARN02-B stories once per frozen reader. Inference only.  python -B read_b.py [--design] [--seconds 90]

In ERGT runs, one substrate pass feeds the reader twice: with its own edge weights and with the same weights on shuffled
token positions. Everything else is identical. The shuffle relabels the tokens of the weight table (rows and columns together,
no token keeps its place, the same shuffle in every world), so all values, row structures and the diagonal survive.
"""
import argparse, random, sys, time
sys.path.insert(0, "<WORK>/opt06/learn02")
from common import *
import read as part_a
from panel import HERE_B, check, folder

ARMS = ("ergt_identity", "ergt_identity_noedge", "arm_b")
TAGS_B = tuple(f"{r}-{s}" for s in SEEDS for r in ARMS)


class Pair(part_a.Reader):
    """`read` of part A, and the paired intervention."""
    def both(self, item):
        real, kept = self.model, {}
        outer, torch = self, self.torch

        class Twice:
            append_query = real.append_query
            def __call__(self, batch):
                state = real.substrate(batch.token_ids, batch.valid, identity_fibre=batch.fibre, intervention="full", intervention_seed=0)
                w, n = state["world_edge_weight"], batch.token_ids.size(1)
                rng, order = random.Random(sha_text(item["id"])), list(range(n))
                while any(i == x for i, x in enumerate(order)):
                    rng.shuffle(order)
                moved = w[:, :, order][:, :, :, order]
                kept["shuffled"] = real.reader(state["psi"], batch, moved)
                kept["changed"] = float((moved - w).abs().mean() / w.abs().mean().clamp_min(1e-12))
                kept["own"] = real.reader(state["psi"], batch, w)
                kept["check"] = bool(torch.equal(real(batch)["pair_logits"], kept["own"])) if item["check"] else None
                return {"pair_logits": kept["own"]}
        self.model = Twice()
        own = self.read(item)
        logits = kept["shuffled"]
        names = list(item["genders"])
        best = logits[0].argmax(-1)
        other = [[names[a], outer.kinship.WORDS[int(best[a, b]) - 1], names[b]] for a in range(len(names)) for b in range(len(names)) if a != b and int(best[a, b])]
        self.model = real
        return own, other, kept["check"], kept["changed"]


def sha_text(t):
    return int(hashlib.sha256(t.encode()).hexdigest()[:12], 16)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--design", action="store_true")
    p.add_argument("--seconds", type=float, default=90)
    a = p.parse_args()
    check(a.design)
    root = folder(a.design)
    stories, began = load(root / "data/stories.json"), time.time()
    file = lambda tag: root / "readings" / (tag + ".json")
    todo = [t for t in TAGS_B if not file(t).exists()]
    with lock("learn02b read"):
        for tag in list(todo):
            if time.time() - began > a.seconds:
                break
            reader, start, own, other, meta = Pair(tag), time.time(), {}, {}, {}
            for n, (i, s) in enumerate(sorted(stories.items())):
                item = dict(id=i, text=s["text"], genders=s["genders"], question=s["question"], check=n < 5)
                if tag.rsplit("-", 1)[0] == "ergt_identity":
                    own[i], other[i], same, moved = reader.both(item)
                    if same is False:
                        raise SystemExit("The split pass differs from the model's own pass: " + i)
                    meta[i] = moved
                else:
                    own[i] = reader.read(item)
            if other:
                save(file(tag + "-shuffled"), dict(readings=other, mean_change=sum(meta.values()) / len(meta)))
            save(file(tag), dict(readings=own, seconds=round(time.time() - start, 1)))
            todo.remove(tag)
            print(tag, len(own), "stories", round(time.time() - start, 1), "s", flush=True)
    print("left", len(todo))


if __name__ == "__main__":
    sys.exit(main())
