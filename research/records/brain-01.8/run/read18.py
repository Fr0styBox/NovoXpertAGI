"""One reading per story with the frozen reader, its own evidence for every link, and two diagnostics from the same forward. Opens no label. python -B read18.py [folder]
M  the maximum over the mentions of one person instead of logsumexp, on the original normalized log pointers. Nothing else changes.
S  every anchor and slot keeps only its best source and target pair, with the original score; then the usual maximum over anchors (optional control)."""
from common18 import *
import fg
from trace_reader import capture as evidence


def main(folder=HERE):
    torch, X, _, reader = E = fg.engine()
    from ergt.nt3 import model as M
    X._traced_reader_forward = X._patched(M.AnchorReader.forward, ((X.READER_PATCHES[0][0], X.READER_PATCHES[0][0] +
        ", {'pointer': pointer, 'person': person, 'where': where, 'flat': flat, 'best': best, 'relation': relation, 'edge': edge}"),), vars(M), "brain012_reader")
    last, point = {}, X._point

    def pointed(*a):
        last["out"] = point(*a)
        return last["out"]
    X._point = pointed
    folder, slots = Path(folder), reader.model.reader.slots
    began, INF = time.time(), float("inf")
    if (folder / "panel.jsonl").exists():
        raise SystemExit("Already read")

    def decode(logits, n):
        """The reader's own rule: the best class of every ordered pair, NONE has score zero."""
        c = logits[:n, :n].argmax(-1)
        return sorted((a, b, K.WORDS[int(c[a, b]) - 1]) for a in range(n) for b in range(n) if a != b and c[a, b])

    def pooled(o, b, person, only_best=False):
        """The forward of the reader after `person`, unchanged; person is [T, E, slots, 2]."""
        rel, src, tgt = o["relation"][0], person[..., 0].permute(0, 2, 1), person[..., 1].permute(0, 2, 1)      # [T, S, R], [T, S, E]
        pair = src[:, :, :, None] + tgt[:, :, None, :]
        pair = pair.masked_fill(torch.eye(pair.shape[-1], dtype=torch.bool), -INF)
        if only_best:
            flat = pair.flatten(2)
            pair = torch.full_like(flat, -INF).scatter(2, flat.argmax(2, keepdim=True), flat.max(2, keepdim=True).values).view_as(pair)
        score = (rel[:, :, None, None, :] + pair[..., None]).masked_fill(~b.valid[0][:, None, None, None, None], -INF).flatten(0, 1)
        best, where = score.max(0)
        return torch.cat((torch.zeros_like(best[..., :1]), best.clamp_min(-1.0e4)), -1), where

    def read(source, path):
      with open(path, "w", encoding="utf-8", newline="\n") as h:
        for item in load(source):
            t0 = time.time()
            if sorted(item["people"]) != sorted(item["genders"]):
                raise SystemExit("People and genders differ")
            item = dict(item, genders={x: item["genders"][x] for x in item["people"]})
            r = fg.Reading(item, *E)
            n, o, b = len(r.names), r.cap.out, r.cap.batch
            full = o["pair_logits"][0]
            logits = full[:n, :n]
            row = dict(id=item["id"], same_bits=X._same_bits(o["pair_logits"], last["out"]["pair_logits"]))
            edges = row["edges"] = sorted((a, b_, w) for a, w, b_ in r.base["rel"])
            mention, member = o["pointer"][0], None                                                         # [T, M, slots, 2]
            who = b.mention_entities[0]
            member = (who[:, None] == torch.arange(b.entity_valid.shape[1])[None])                            # [M, E]
            spread = mention[:, :, None].masked_fill(~member[None, :, :, None, None], -1.0e4)
            again, _ = pooled(o, b, torch.logsumexp(spread, 1).clamp_min(-1.0e4))
            hard, at = pooled(o, b, spread.max(1).values.clamp_min(-1.0e4))
            sharp, _ = pooled(o, b, o["person"][0], True)
            off = ~torch.eye(n, dtype=torch.bool)
            row["rebuilt_error"] = float((again[:n, :n] - logits)[off].abs().max())
            row["decode_agrees"] = decode(full, n) == edges
            row["mentions"] = [int((who == e).sum()) for e in range(n)]
            row["hard"], row["sharp"] = decode(hard, n), decode(sharp, n)
            row["margins"], row["evidence"], row["max_diagnostic"] = [], [], []
            name = lambda c: "NONE" if c == 0 else K.WORDS[c - 1]
            for a, c, w in edges:
                k = K.WORD_INDEX[w]
                def top(v):
                    u = v.clone(); s = float(u[k]); u[k] = -INF
                    return s, int(u.argmax()), float(u.max())
                s, rival, second = top(logits[a, c])
                row["margins"].append(s - second)
                z = evidence(b=0, source=a, target=c, word_index=k - 1, slots=slots, flat=o["flat"], where=o["where"], best=o["best"], relation=o["relation"], person=o["person"], pointer=o["pointer"],
                             mentions=b.mention_entities, positions=b.mention_positions, edge=o["edge"])
                ends = {e: [z[e]["log_probability"], max(m["share_within_entity"] for m in z[e]["mentions"]), len(z[e]["mentions"])] for e in ("source", "target")}
                row["evidence"].append(dict(anchor=z["anchor"], slot=z["slot"], ties=len(z["tied_positions"]), residual=z["score_residual"], score=z["score"], **ends))
                s2, rival2, second2 = top(hard[a, c])
                row["max_diagnostic"].append(dict(score=s, runner_up=name(rival), runner_up_score=second, none=0.0, hard_score=s2, hard_runner_up=name(rival2), hard_runner_up_score=second2, hard_anchor=int(at[a, c, k - 1]) // slots, hard_slot=int(at[a, c, k - 1]) % slots,
                                                  bound=s - second + __import__("math").log(ends["source"][1]) + __import__("math").log(ends["target"][1]) - z["score_residual"]))
            row["scores"] = [[[round(x, 4) for x in line] for line in rows_] for rows_ in logits[:, :, 1:].tolist()]
            row["seconds"] = round(time.time() - t0, 3)
            h.write(json.dumps(row) + "\n")
      R = rows(path)
      print(path.name, "stories", len(R), "seconds", round(time.time() - began, 1), "same bits", all(x["same_bits"] for x in R), "decoded alike", all(x["decode_agrees"] for x in R), "largest rebuild error", max(x["rebuilt_error"] for x in R))
    read(folder / "items.json", folder / "panel.jsonl")
    read("<WORK>/brain018/pre/old-story.json", folder / "old-story.jsonl")               # the e5 story of 01.7, only to test the code of M


if __name__ == "__main__":
    main(*sys.argv[1:])
