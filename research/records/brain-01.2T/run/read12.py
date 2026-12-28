"""The base reading, the reader's evidence and arm A's rereading. python -B read12.py panel|history [seconds]. Restartable. Opens no label."""
from common12 import *
import fg
from trace_reader import capture as evidence


def main(what, seconds):
    torch, X, _, reader = E = fg.engine()
    from ergt.nt3 import model as M
    # A read-only copy of the reader's forward that also hands out its own scores.
    X._traced_reader_forward = X._patched(M.AnchorReader.forward, ((X.READER_PATCHES[0][0], X.READER_PATCHES[0][0] +
        ", {'pointer': pointer, 'person': person, 'where': where, 'flat': flat, 'best': best, 'relation': relation, 'edge': edge}"),), vars(M), "brain012_reader")
    last, point = {}, X._point

    def pointed(*a):
        last["out"] = point(*a)
        return last["out"]
    X._point = pointed
    items = load(HERE / "items.json") if what == "panel" else load("<WORK>/brain01/run/fg-items.json")["donor"]
    path, began = HERE / f"{what}.jsonl", time.time()
    done = {json.loads(l)["id"] for l in path.read_text().splitlines()} if path.exists() else set()

    def scored(rel, logits):
        edges = sorted((a, b, w) for a, w, b in rel)
        out = []
        for a, b, w in edges:
            v = logits[a, b].clone()
            c = K.WORD_INDEX[w]
            top, v[c] = float(v[c]), float("-inf")
            out.append(top - float(v.max()))
        return edges, out

    with open(path, "a", encoding="utf-8") as h:
        for item in items:
            if item["id"] in done:
                continue
            if time.time() - began > seconds:
                break
            t0 = time.time()
            r = fg.Reading(item, *E)                        # one capture, then one replay without a change
            n, cap = len(r.names), r.cap
            logits = cap.out["pair_logits"][0, :n, :n]
            row = dict(id=item["id"], k=item["k"], status=r.base["answer"], same_bits=X._same_bits(cap.out["pair_logits"], last["out"]["pair_logits"]))
            row["edges"], row["margins"] = scored(r.base["rel"], logits)
            if what == "panel":
                o, b, ev = cap.out, cap.batch, []
                for a, c, w in row["edges"]:
                    try:
                        z = evidence(b=0, source=a, target=c, word_index=K.WORD_INDEX[w] - 1, slots=reader.model.reader.slots, flat=o["flat"], where=o["where"], best=o["best"],
                                     relation=o["relation"], person=o["person"], pointer=o["pointer"], mentions=b.mention_entities, positions=b.mention_positions, edge=o["edge"])
                        ev.append(dict(anchor=z["anchor"], slot=z["slot"], ties=len(z["tied_positions"]), residual=z["score_residual"], score=z["score"],
                                       source=[z["source"]["log_probability"], max(m["share_within_entity"] for m in z["source"]["mentions"]), len(z["source"]["mentions"])],
                                       target=[z["target"]["log_probability"], max(m["share_within_entity"] for m in z["target"]["mentions"]), len(z["target"]["mentions"])]))
                    except ValueError as error:
                        ev.append(dict(error=str(error)))
                row["evidence"] = ev
                row["logits"] = [[[round(x, 3) for x in line] for line in rows] for rows in logits[:, :, 1:].tolist()]
                t1 = time.time()
                joint, accepted = fg.reread(r, r.flags(r.base["rel"])) if r.flags(r.base["rel"]) else (r.base, 0)
                row["A"] = dict(accepted=accepted, replays=r.replays - 1, seconds=round(time.time() - t1, 3))
                row["A"]["edges"], row["A"]["margins"] = scored(joint["rel"], last["out"]["pair_logits"][0, :n, :n] if accepted else logits)
                row["base_seconds"] = round(t1 - t0, 3)
            h.write(json.dumps(row) + "\n")
            h.flush()
    print(what, "left", len(items) - len(path.read_text().splitlines()), "seconds", round(time.time() - began, 1))


if __name__ == "__main__":
    with ledger("read " + sys.argv[1]):
        main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 240)
