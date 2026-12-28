"""Shared parts of Brain 01.2T. Selection side: no label is read here."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
HERE = Path(__file__).resolve().parent
KIT = Path("<WORK>/brain012/kit")
sys.path[:0] = [str(KIT), "<WORK>/brain01/run"]
import common as old
from common import digest, json, load, random, save, sha, time
from ask_policy import Claim, bucket, learn, plan
from audit_visibility import lacks_cue, text_index
from trace_nt3 import exact_group, groups, plan_trace, probes, tier, trace

BASE = HERE.parent
SEALED = BASE / "sealed"
QS, SALT = (0, 10, 25, 50), "brain-01.2-fixed"
K, G, RULES, POOL, NAMES = old.resources()


class ledger:
    FILE, CAP = Path("<WORK>/brain012/run/LEDGER.jsonl"), 20 * 60

    def __init__(self, what):
        self.what = what

    def __enter__(self):
        if self.spent() > self.CAP:
            raise SystemExit("Time cap reached")
        self.t, self.c = time.time(), time.process_time()

    def __exit__(self, kind, *rest):
        with open(self.FILE, "a", encoding="utf-8") as h:
            h.write(json.dumps(dict(what=self.what, seconds=round(time.time() - self.t, 1), cpu=round(time.process_time() - self.c, 1), failed=kind is not None)) + "\n")

    @classmethod
    def spent(cls):
        return sum(json.loads(l)["seconds"] for l in cls.FILE.read_text().splitlines()) if cls.FILE.exists() else 0


class Story:
    """What a selector's trusted sidecar may see: text, genders, question, and one reading with its scores."""
    def __init__(self, item, edges, margins, logits=None):
        self.id, self.k, self.names = item["id"], item["k"], list(item["genders"])
        self.sex = [item["genders"][n] for n in self.names]
        self.query = tuple(self.names.index(n) for n in item["question"])
        self.C = frozenset(tuple(e) for e in edges)                       # (source, target, word)
        self.margin = {tuple(e): m for e, m in zip(edges, margins)}
        self.logits = logits
        self.index = text_index(item["text"], self.names, K.LEXICON)
        pair = {(a, b): w for a, b, w in self.C}
        self.groups, self.claims = {}, {}
        for g in groups(self.C, self.inverse):
            here = g & self.C
            alert = any((r := pair.get((b, a))) is None or K.LEXICON[r][0] != K.INVERSE_TYPE[K.LEXICON[w][0]] for a, b, w in here)
            cue = any(lacks_cue(self.index, (a, b), w, K.LEXICON, K.INVERSE_TYPE) for a, b, w in here)
            uid = self.uid(g)
            self.groups[uid] = g
            self.claims[uid] = Claim(uid, min(self.margin[e] for e in here), alert, cue)

    def uid(self, group):
        return digest(["74100009", self.id, sorted(map(list, group))])[:20]

    def inverse(self, e):
        return e[1], e[0], K.inverse_word(e[2], self.sex[e[0]])

    def solve(self, edges):
        return K.solve(sorted(edges), *self.query, RULES)

    def trace(self, edges):
        return trace(edges, self.query, lambda a, b: K.compose(a, b, RULES), self.solve)

    def tiers(self, edges):
        """Tier of every canonical claim of a graph, from the graph and the question only."""
        t = self.trace(edges)
        return t, {self.uid(g): tier(t, g, p) for g, p in probes(edges, t, self.inverse, self.solve).items()}

    def apply(self, replies):
        """The arm's own snapshot with a set of replies: {group: bool}. Independent of their order."""
        yes = [g for g, r in replies.items() if r]
        slots, gone = {e[:2] for g in yes for e in g}, {e for g, r in replies.items() if not r for e in g}
        return frozenset({e for e in self.C if e not in gone and e[:2] not in slots} | {e for g in yes for e in g})


class Walk:
    """Arms S and P on one stratum: choose, ask one question, rebuild that story, choose again."""
    def __init__(self, stories, proposals, tiers):
        self.S, self.proposals = {s.id: s for s in stories}, proposals
        self.replies, self.made, self.table = {i: {} for i in self.S}, dict.fromkeys(self.S, 0), {}
        self.budget = 10 if proposals else 0                  # proposals left in this stratum
        for s in stories:
            self.table[s.id] = self.options(s, tiers[s.id])

    def key(self, rank, claim):
        return -rank, -float(claim.inverse_alert or claim.no_text_support), claim.margin, digest([SALT, claim.uid])

    def options(self, s, tiers=None):
        now, asked = s.apply(self.replies[s.id]), {s.uid(g) for g in self.replies[s.id]}
        out = s.solve(now)
        if tiers is None:
            tiers = s.tiers(now)[1]
        found = [(self.key(t, s.claims[u]), s.groups[u], False) for u, t in tiers.items() if u not in asked and u in s.claims]
        if self.budget and out["answer"] is None and self.made[s.id] < 3:
            taken, best = {frozenset(e[:2]) for e in now} | {frozenset(s.query)}, []      # never the question itself
            n = len(s.names)
            for a in range(n):
                for b in range(a + 1, n):
                    if frozenset((a, b)) in taken:
                        continue
                    options = []
                    for w in K.WORDS:
                        g = exact_group((a, b, w), s.inverse)
                        if len(g) == 2 and s.uid(g) not in asked:
                            options.append((-max(s.logits[x][y][K.WORD_INDEX[v] - 1] for x, y, v in g), sorted(g)))
                    if options:
                        best.append(min(options))
            for distance, g in sorted(best):
                if s.solve(now | set(g))["answer"] is not None:
                    g = frozenset(map(tuple, g))
                    found.append(((-0.5, 0.0, distance, s.uid(g)), g, True))
                    break
        return sorted(found, key=lambda x: x[0])

    def run(self, limit, ask):
        log = []
        while len(log) < limit:
            view = {i: [x for x in o if self.budget or not x[2]] for i, o in self.table.items()}
            key, i = min((o[0][0], i) for i, o in view.items() if o)
            _, group, proposal = view[i][0]
            reply = ask(i, group)
            self.replies[i][group] = reply
            self.made[i] += proposal
            self.budget -= proposal
            log.append(dict(story=i, group=sorted(map(list, group)), rank=-key[0], proposal=proposal, reply=reply))
            self.table[i] = self.options(self.S[i])
        return log
