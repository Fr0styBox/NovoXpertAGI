"""Shared parts of Brain 01.3. Planner side: Q1, text, genders and one reading. No label and no future question is read here."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = ["<WORK>/brain013/kit", "<WORK>/brain012/run"]
import common12 as c12
from common12 import Claim, G, K, NAMES, POOL, RULES, old, bucket, digest, exact_group, json, load, plan, random, save, sha, time, trace
from pilot_tools import choose, proof_control, verify

BASE, SEALED = HERE.parent, HERE.parent / "sealed"
QS, SALT = (0, 10, 25), "brain-01.2-fixed"
LEDGER = Path("<WORK>/brain013/run/LEDGER.jsonl")
c12.ledger.FILE, c12.ledger.CAP = LEDGER, 25 * 60
ledger = c12.ledger
ASSUMED = 0.05                                                        # arm D's fixed belief about the checker, at every real error rate


class Story(c12.Story):
    def __init__(self, item, edges, margins, logits=None):
        super().__init__(item, edges, margins, logits)
        self.memo, self.untraced = {}, 0

    def ask(self, graph, veto=frozenset(), query=None, fill=True):
        """The common answering view: solve; without an answer fill unambiguous empty reverse slots once and solve again.
        Returns (answer, status, used fill). Filled edges never leave this function."""
        query = query or self.query
        key = (graph, veto, query, fill)
        if key not in self.memo:
            out, used = K.solve(sorted(graph), *query, RULES), False
            if out["answer"] is None and fill and (more := self.reverse(graph, veto)):
                out, used = K.solve(sorted(graph | more), *query, RULES), True
            self.memo[key] = out["answer"], out["status"], used
        return self.memo[key]

    def reverse(self, graph, veto):
        have = {e[:2] for e in graph}
        out = set()
        for e in graph:
            f = self.inverse(e)
            if f[:2] not in have and self.inverse(f) == e and f not in veto:
                out.add(f)
        return frozenset(out)

    def state(self, replies):
        """(graph, veto) after a set of applied replies {group: bool}."""
        return self.apply(replies), frozenset(e for g, r in replies.items() if not r for e in g)

    def proof(self, graph, veto):
        """Claims in any minimum proof of the visible answer or of tied answers, in the raw graph and in the answering view."""
        kept = frozenset()
        for g in (graph, graph | self.reverse(graph, veto)):
            try:
                t = self.trace(g)
            except ValueError:                                        # counted; the story then has no proof set
                self.untraced += 1
                break
            kept |= t.may
            if t.outcome["answer"] is not None:
                break
        return kept

    def ranks(self, replies):
        """{uid: (tier, in proof)} for every emitted claim that is still in play. Both hypothetical replies go through the answering view."""
        graph, veto = self.state(replies)
        now, kept, asked = self.ask(graph, veto)[0], self.proof(graph, veto), {self.uid(g) for g in replies}
        out, notes = {}, dict(outside=0, filled=0)
        for uid, g in self.groups.items():
            if uid in asked or not g & graph:
                continue
            ends, filled = {}, False
            for r in (False, True):
                ends[r], _, used = self.ask(*self.state({**replies, g: r}))
                filled |= used
            inside = bool(g & kept)
            switch = now is not None and ends[False] not in (None, now)
            notes["outside"] += switch and not inside
            out[uid] = (2 if switch and inside else 1 if now is None and (ends[False] or ends[True]) else 0), inside
            notes["filled"] += out[uid][0] > 0 and filled
        return out, notes


def tie(uid):
    return digest([SALT, uid])


def h_key(c):
    return -float(c.inverse_alert or c.no_text_support), c.margin, tie(c.uid)


class Loop:
    """Arms S and P on one stratum: ask, rebuild that story, ask again."""
    def __init__(self, stories, ranks, proposals):
        self.S, self.proposals = {s.id: s for s in stories}, proposals
        self.replies, self.asked, self.made, self.left = {i: {} for i in self.S}, {i: set() for i in self.S}, dict.fromkeys(self.S, 0), 10 if proposals else 0
        self.table = {i: self.options(s, ranks[i]) for i, s in self.S.items()}

    def options(self, s, ranks=None):
        ranks = ranks or s.ranks(self.replies[s.id])[0]
        found = [((-t, *h_key(s.claims[u])), s.groups[u], u, False) for u, (t, _) in ranks.items() if u not in self.asked[s.id]]
        graph, veto = s.state(self.replies[s.id])
        if self.left and self.made[s.id] < 3 and s.ask(graph, veto)[0] is None:
            taken, best, n = {frozenset(e[:2]) for e in graph} | {frozenset(s.query)}, [], len(s.names)
            for a in range(n):
                for b in range(a + 1, n):
                    if frozenset((a, b)) not in taken:
                        choice = [(-max(s.logits[x][y][K.WORD_INDEX[v] - 1] for x, y, v in g), sorted(g)) for w in K.WORDS
                                  if len(g := exact_group((a, b, w), s.inverse)) == 2 and s.uid(g) not in self.asked[s.id] and not g & veto]
                        if choice:
                            best.append(min(choice))
            for distance, g in sorted(best):
                g = frozenset(map(tuple, g))
                if s.ask(*s.state({**self.replies[s.id], g: True}))[0] is not None:
                    found.append(((-0.5, 0.0, distance, s.uid(g)), g, s.uid(g), True))
                    break
        return sorted(found, key=lambda x: x[0])

    def run(self, limit, reply):
        log = []
        while len(log) < limit:
            view = {i: [x for x in o if self.left or not x[3]] for i, o in self.table.items()}
            key, i = min((o[0][0], i) for i, o in view.items() if o)
            _, group, uid, proposal = view[i][0]
            r = reply(i, uid, group, "A")
            self.replies[i][group] = r
            self.asked[i].add(uid)
            self.made[i] += proposal
            self.left -= proposal
            log.append(dict(story=i, uid=uid, rank=-key[0], proposal=proposal, reply=r, applied=r, charge=1))
            self.table[i] = self.options(self.S[i])
        return log
