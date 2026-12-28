"""The frozen score13.py on the re-indexed hidden questions. One repair of the count: when a noisy checker confirms two contradictory claims, an
ordered pair carries two labels; it is then always counted as wrong (score13 kept an arbitrary one of the two)."""
import score13
from score13 import *


def look(self, i, graph, veto, first=score13.Judge.look):
    row = first(self, i, graph, veto)
    if len({e[:2] for e in graph}) < len(graph):
        mine, true = ({p: {e[2] for e in g if e[:2] == p} for p in {e[:2] for e in g}} for g in (graph, self.gold[i]))
        row["pairs"] = float(sum(mine.get(p) != true.get(p) for p in set(mine) | set(true)))
        row["exact"] = float(row["pairs"] == 0)
    return row


score13.Judge.look = look
if __name__ == "__main__":
    with ledger("score, hidden questions re-indexed"):
        r = main(HERE, SEALED / "reindexed")
    a, b = load(HERE / "scores-misindexed.json"), load(HERE / "scores.json")
    keep = [f for f in FIELDS if f not in ("q2", "q3", "future", "wrong_future", "open_future")]
    print("Q1, graph and cost equal to the first scoring:", a["costs"] == b["costs"] and all(a["arms"][c][h][f] == b["arms"][c][h][f] for c in b["arms"] for h in b["arms"][c] for f in keep))
    print("digest", digest(b))
    show(r)
