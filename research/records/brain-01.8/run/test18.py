"""The five mandatory fixture groups of 01-PILOT section 3 and the gate cases of the plan, on the actual candidate store. Synthetic donors only. python -B test18.py"""
from common18 import *
from disputes import *
import shutil, tempfile, unittest
from itertools import permutations
import mini_kin
STORE, SCOPE, OTHER = "<WORK>/brain015/store", "fixture", "fixture-other"
W = tuple(product("abc", "pqr"))
one = lambda uid, j, root=None, blind=(): Donor(uid, root or "f-" + uid, tuple(None if i in blind else "says-" + w[j] for i, w in enumerate(W)), tuple(frozenset() if i in blind else frozenset({j}) for i in range(len(W))))
two = lambda uid, root=None: Donor(uid, root or "f-" + uid, tuple("says-" + "".join(w) for w in W), (frozenset({0, 1}),) * len(W))
D = {d.uid: d for d in (two("A"), two("B"), one("P0", 0), one("P1", 1), two("Q"), two("R"), two("S"), two("U"), one("V0", 0), one("half", 0, blind=(3, 4, 5)))}
REG = {u: d.root for u, d in D.items()} | {"QQ": "f-Q"}
T = lambda w: "says-" + w


def job(qs=None, **more):
    return dict(worlds=W, slots=[["s", "0"], ["s", "1"]], register=REG, expected={}, forecasts={u: [d.ans, [sorted(s) for s in d.slots]] for u, d in D.items()} | {u + ".x": [D["Q"].ans, [sorted(s) for s in D["Q"].slots]] for u in D}, **more)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="b17-"))
        self.n = 0

    def tearDown(self):
        shutil.rmtree(self.dir)

    def file(self):
        self.n += 1
        return self.dir / f"{self.n}.sqlite3"

    def run_(self, *steps, path=None, gates="end"):
        """steps: ('receipt'|'challenge', question, mode, value[, alias]) | ('withdraw', question) | ('gate',). A new connection for every step, so each one is a restart."""
        path, J, log = path or self.file(), job(), []
        for s in steps:
            with open_world(path, STORE) as w:
                if s[0] == "withdraw":
                    w.withdraw(OWNER, CHECKER, CHECKER + "/" + s[1], 1)
                elif s[0] == "alias":
                    w.remove_alias(OWNER, CHECKER, CHECKER + "/" + s[1], 1)
                elif s[0] != "gate":
                    log.append(deliver(w, SCOPE, J, *s[1:4], s[0], alias=s[4] if len(s) > 4 else None))
                if s[0] == "gate" or gates == "each":
                    gate_pass(w, SCOPE, J)
        with open_world(path, STORE) as w:
            st = gate_pass(w, SCOPE, J)
            again = gate_pass(w, SCOPE, J)
            self.assertEqual(st, again)
        self.path, self.log = path, log
        return st


LESSON = [("receipt", "A", "TERM", T("ap")), ("receipt", "B", "TERM", T("ap"))]


class Group1(Base):
    """Two learned values, one exposed; a NO that names no culprit; unknown forecasts; a tie."""
    def test_yes_vouches_for_one_slot_only(self):
        d = Desk(W, D, lambda u: [])
        self.assertEqual(d.exposes(D["P0"], {0: "a", 1: "p"}), [0])
        s = self.run_(*LESSON, ("challenge", "P0", "YES", T("a")))
        self.assertEqual(s["view"]["status"], "COMPATIBLE")
        self.assertEqual({int(k): v for k, v in s["view"]["flags"].items()}, {0: "FORCED_IN_VIEW", 1: "UNRESOLVED"})
        self.assertEqual(s["live"], {0: "a", 1: "p"})

    def test_no_on_a_pair_names_no_culprit(self):
        s = self.run_(*LESSON, ("challenge", "Q", "NO", T("ap")))
        self.assertEqual(s["view"]["status"], "DISPUTED")
        self.assertEqual(set(s["view"]["flags"].values()), {"UNRESOLVED"})
        self.assertEqual((s["live"], s["candidate"], s["view"]["preview"]), ({}, {}, {}))
        self.assertIn([i for i, w in enumerate(W) if w == ("a", "q")][0], s["view"]["alive"])

    def test_unknown_forecast_is_never_a_no(self):
        self.assertEqual(surviving(W, D["half"], "NO", T("a")), frozenset(range(3, 9)))
        self.assertEqual(surviving(W, D["half"], "TERM", T("a")), frozenset(range(0, 6)))
        s = self.run_(*LESSON, ("challenge", "half", "UNKNOWN", None))
        self.assertEqual((s["view"]["status"], s["live"]), ("UNCHECKED", {0: "a", 1: "p"}))

    def test_real_unknown_reply_changes_nothing_and_is_charged(self):
        d = Desk(W, D, lambda u: [])
        snap = dict(id="s", receipts=[["A", T("ap")], ["B", T("ap")]], rules={0: "a", 1: "p"})
        out = play(d, snap, ["Q", "R"], dict(uid="Q", expected=T("ap")), lambda u, s: None)
        for a in "UBDTRHV":
            self.assertEqual(out[a]["view"]["served"], {0: "a", 1: "p"})
        self.assertEqual(len(out["R"]["asked"]), 1)

    def test_tie_gives_no_vote(self):
        t = Donor("tie", "f-tie", (None,) * 9, (frozenset(),) * 9)
        self.assertEqual(gate(W, [(D["A"], T("ap")), (t, T("ap"))])[0], {})


class Group2(Base):
    """A negative record before, after, across restarts, in duplicate; supports, scopes, withdrawal, late copies, rebuild."""
    def test_every_arrival_order_gives_one_view(self):
        steps = [*LESSON, ("challenge", "Q", "TERM", T("aq")), ("challenge", "R", "TERM", T("aq"))]
        views = [self.run_(*p, gates=g) for p in permutations(steps) for g in ("end", "each")]
        self.assertTrue(all(v == views[0] for v in views))
        self.assertEqual((views[0]["view"]["status"], views[0]["live"], views[0]["candidate"]), ("DISPUTED", {}, {0: "a", 1: "q"}))

    def test_disputed_receipts_cannot_admit_themselves_again(self):
        s = self.run_(*LESSON, ("gate",), ("challenge", "Q", "NO", T("ap")), ("gate",), ("gate",), ("receipt", "A", "TERM", T("ap"), "copy-of-A"), ("gate",))
        self.assertEqual((s["view"]["status"], s["live"]), ("DISPUTED", {}))

    def test_duplicates_count_once(self):
        a = self.run_(*LESSON, ("challenge", "Q", "TERM", T("aq")))
        b = self.run_(*LESSON, ("challenge", "Q", "TERM", T("aq")), ("challenge", "Q", "TERM", T("aq"), "peer-report"), ("challenge", "Q", "TERM", T("aq")))
        self.assertEqual(a, b)
        self.assertEqual(b["candidate"], {})

    def test_withdrawn_objection_and_late_copy(self):
        s = self.run_(*LESSON, ("challenge", "Q", "NO", T("ap")), ("gate",), ("withdraw", "Q"))
        self.assertEqual((s["view"]["status"], s["live"]), ("UNCHECKED", {0: "a", 1: "p"}))
        self.assertEqual(s["revoked"], ["f-Q"])
        s = self.run_(("challenge", "Q", "NO", T("ap"), "late-copy"), path=self.path)
        self.assertEqual((self.log, s["live"]), (["revoked"], {0: "a", 1: "p"}))

    def test_removed_supporting_source(self):
        s = self.run_(*LESSON, ("gate",), ("withdraw", "B"))
        self.assertEqual((s["view"]["status"], s["live"]), ("NO_LESSON", {}))

    def test_alias_removed_source_stays(self):
        s = self.run_(*LESSON, ("receipt", "A", "TERM", T("ap"), "second-name"), ("alias", "second-name"))
        self.assertEqual(s["live"], {0: "a", 1: "p"})

    def test_other_scope_is_untouched(self):
        self.run_(*LESSON)
        with open_world(self.path, STORE) as w:
            for u in "AB":
                deliver(w, OTHER, job(), u, "TERM", T("ap"), "receipt", alias="other-" + u)
            gate_pass(w, OTHER, job())
            deliver(w, SCOPE, job(), "Q", "NO", T("ap"), "challenge")
            gate_pass(w, SCOPE, job())
            self.assertEqual((state(w, SCOPE, job())["live"], state(w, OTHER, job())["live"]), ({}, {0: "a", 1: "p"}))

    def test_stale_rules_are_not_served(self):
        self.run_(*LESSON)
        with open_world(self.path, STORE) as w:
            self.assertEqual(served(w, SCOPE, job(), True)["experimental"], {0: "a", 1: "p"})
            deliver(w, SCOPE, job(), "Q", "TERM", T("aq"), "challenge")
            x = served(w, SCOPE, job(), True)
            self.assertEqual((x["experimental"], x["stale"], x["committed_branches"]), ({}, 2, [{}]))

    def test_new_support_withdrawn_and_alternate_source(self):
        base = [*LESSON, ("challenge", "Q", "TERM", T("aq")), ("challenge", "R", "TERM", T("aq"))]
        s = self.run_(*base, ("withdraw", "R"), ("challenge", "R", "TERM", T("aq"), "late"))
        self.assertEqual((s["candidate"], s["live"], s["view"]["status"]), ({}, {}, "DISPUTED"))
        s = self.run_(*base, ("challenge", "S", "TERM", T("aq")), ("withdraw", "R"))
        self.assertEqual(s["candidate"], {0: "a", 1: "q"})

    def test_third_receipt_for_and_against(self):
        """No majority: an ordinary third receipt is recomputed with the others, in any order."""
        for extra, lesson, status in ((("receipt", "U", "TERM", T("ap")), {0: "a", 1: "p"}, "UNCHECKED"), (("receipt", "U", "TERM", T("aq")), {}, "RECEIPTS_CONFLICT")):
            vs = [self.run_(*p) for p in permutations([*LESSON, extra])]
            self.assertTrue(all(v == vs[0] for v in vs))
            self.assertEqual((vs[0]["live"], vs[0]["view"]["status"]), (lesson, status))

    def test_independently_supported_good_slot_survives(self):
        """Slot 0 also rests on two other families that the challenge does not contradict. The dispute about slot 1 must not take it away."""
        s = self.run_(*LESSON, ("receipt", "P0", "TERM", T("a")), ("receipt", "V0", "TERM", T("a")), ("challenge", "Q", "TERM", T("aq")))
        self.assertEqual((s["view"]["status"], s["live"]), ("DISPUTED", {0: "a"}))

    def test_conflicting_challenges(self):
        s = self.run_(*LESSON, ("challenge", "Q", "TERM", T("aq")), ("challenge", "R", "TERM", T("ar")))
        self.assertEqual((s["view"]["status"], s["live"], s["candidate"]), ("CONFLICT", {}, {}))
        self.assertEqual(sorted(map(str, s["view"]["branches"])), sorted(map(str, [{}, {"0": "a", "1": "p"}])))

    def test_second_question_of_one_family_is_refused(self):
        self.run_(*LESSON, ("challenge", "Q", "TERM", T("aq")), ("challenge", "Q.x", "TERM", T("aq")))
        self.assertTrue(self.log[-1].startswith("refused"))

    def test_clean_rebuild(self):
        a = self.run_(*LESSON, ("gate",), ("challenge", "Q", "TERM", T("aq")), ("gate",), ("challenge", "R", "TERM", T("aq")), ("gate",), ("withdraw", "B"))
        b = self.run_(("challenge", "R", "TERM", T("aq")), ("challenge", "Q", "TERM", T("aq")), LESSON[0])
        self.assertEqual({k: a[k] for k in ("live", "candidate", "view", "active")}, {k: b[k] for k in ("live", "candidate", "view", "active")})


class Group3(unittest.TestCase):
    """Optional rule, two interchangeable rules with a joint cut, a longer surviving proof and a losing label that becomes a tie. Full re-solve under every mask."""
    def test_masks(self):
        t = sorted(L.inverse)
        keys = {(t[0], t[1]): t[6], (t[2], t[3]): t[6], (t[4], t[5]): t[7], (t[7], t[5]): t[6], (t[1], t[0]): t[8], (t[8], t[3]): t[9]}
        w = lambda k: L.word_of[t[k], sorted({s for _, s in L.word_of})[0]]
        e, q = [(0, 1, w(0)), (1, 9, w(1)), (0, 2, w(2)), (2, 9, w(3)), (0, 3, w(4)), (3, 4, w(5)), (4, 9, w(5)), (0, 5, w(1)), (5, 6, w(0)), (6, 9, w(3))], (0, 9)
        other = mini_kin.make(L.words, L.word_of)
        full = L.look(e, q, keys)
        ks = list(keys)
        may, must = self.used(full, ks, False), self.used(full, ks, True)
        self.assertEqual((must, may), (set(), set(ks[:2])))
        wrong_union, seen, reused = 0, set(), 0
        for n in range(64):
            off = {k for i, k in enumerate(ks) if n >> i & 1}
            table = {k: v for k, v in keys.items() if k not in off}
            a, b = L.solve(e, q, table), other(e, *q, table)
            self.assertEqual({k: a[k] for k in b}, b)
            self.assertEqual({k: L.look(e, q, table).outcome[k] for k in ("answer", "cost", "status")}, {k: a[k] for k in ("answer", "cost", "status")})
            seen.add((a["status"], a["cost"]))
            if not off & may:                                   # incremental: no cheapest proof was touched
                reused += 1
                self.assertEqual((a["answer"], a["cost"]), (full.outcome["answer"], full.outcome["cost"]))
            wrong_union += not off & must and a["answer"] != full.outcome["answer"]
        self.assertEqual(reused, 16)
        self.assertTrue(wrong_union)                            # "no single rule was necessary" is not a proof
        self.assertEqual(seen, {("answered", 2), ("answered", 3), ("tie", 3), ("no_path", None)})

    def used(self, tr, ks, need):
        def go(n):
            if tr.costs[n] == 1:
                return set()
            parts = [{(L.words[i[2]][0], L.words[j[2]][0])} | go(i) | go(j) for i, j in tr.parents[n]]
            return set.intersection(*parts) if need else set.union(*parts)
        return go(tr.roots[0])


class Group4(Base):
    """A faulty teacher, its duplicated reports, a conflicting revision, a mirrored claim, an independent source."""
    def test_wrong_no_on_a_clean_lesson(self):
        s = self.run_(*LESSON, ("challenge", "Q", "NO", T("ap")))
        self.assertEqual(s["live"], {})                         # the isolated view holds it back
        self.assertIn({"0": "a", "1": "p"}, s["view"]["branches"])     # the lesson is still one of the kept alternatives
        s = self.run_(("withdraw", "Q"), path=self.path)
        self.assertEqual(s["live"], {0: "a", 1: "p"})

    def test_peer_reports_and_mirror_are_one_source(self):
        s = self.run_(*LESSON, ("challenge", "Q", "TERM", T("aq")), ("challenge", "Q", "TERM", T("aq"), "peer-1"), ("challenge", "Q", "TERM", T("aq"), "peer-2"), ("challenge", "Q.x", "TERM", T("aq")))
        self.assertEqual((s["candidate"], len([o for o in s["observations"] if o["role"] == "challenge"])), ({}, 1))
        s = self.run_(("challenge", "R", "TERM", T("aq")), path=self.path)
        self.assertEqual(s["candidate"], {0: "a", 1: "q"})

    def test_conflicting_reports_of_one_family_count_for_nothing(self):
        s = self.run_(*LESSON, ("challenge", "Q", "TERM", T("aq")), ("challenge", "Q", "TERM", T("ar"), "peer"))
        self.assertEqual((s["disputed"], s["live"]), (["f-Q"], {0: "a", 1: "p"}))

    def test_unknown_origin(self):
        s = self.run_(*LESSON, ("challenge", "stranger", "NO", T("ap")))
        self.assertEqual((self.log[-1], s["live"]), ("unresolved", {0: "a", 1: "p"}))


class Group5(Base):
    """A provisional result cannot act; order and names of people do not matter."""
    def test_candidate_never_leaves_the_shadow(self):
        s = self.run_(*LESSON, ("challenge", "Q", "TERM", T("aq")), ("challenge", "R", "TERM", T("aq")))
        with open_world(self.path, STORE) as w:
            cand = [r for r in w.project(OWNER, SCOPE)["records"] if r["origin"] == "candidate-rules"]
            self.assertTrue(cand and all(r["state"] == "proposed" for r in cand))
            self.assertEqual(rules_of(w, SCOPE, "rules"), {})
            self.assertEqual(w.evidence(OWNER, SCOPE)["active"].keys(), {"f-A", "f-B", "f-Q", "f-R"})      # a rule is no observation and no origin
            with self.assertRaises(Exception):
                w.admit_evidence(Key(OWNER, "candidate-rules", RECEIPT, "self", 1), "lesson", SCOPE, dict(slot=["s", "0"], value="a"), BY, "supported", root="f-self")
            up = w.admit_evidence(Key(OWNER, "x", RECEIPT, "from-candidate", 1), "observation", SCOPE, dict(question="Q", mode="TERM", value=T("aq"), role="receipt"), BY, "supported", upstream=[cand[0]["key"]])
            self.assertNotIn("x", {o["root"] for o in observed(w, SCOPE)})
            self.assertEqual(len(observed(w, SCOPE)), 4, up)
            self.assertEqual(served(w, SCOPE, job(), False)["experimental"], {})

    def test_preview_is_not_served(self):
        s = self.run_(*LESSON, ("challenge", "Q", "TERM", T("aq")))
        self.assertEqual(({int(k): v for k, v in s["view"]["preview"].items()}, s["candidate"]), ({0: "a", 1: "q"}, {}))
        with open_world(self.path, STORE) as w:
            self.assertEqual(served(w, SCOPE, job(), True)["experimental"], {})

    def test_renumbered_people(self):
        rng, w = random.Random(5), sorted(L.words)
        for trial in range(6):
            n = 7
            sexes = [rng.choice(sorted({s for _, s in L.words.values()})) for _ in range(n)]
            e = [(i, i + 1, rng.choice(w)) for i in range(n - 1)] + [(1, 4, rng.choice(w))]
            p = list(range(n)); rng.shuffle(p)
            f = [(p[a], p[b], x) for a, b, x in e]; rng.shuffle(f)
            sex2 = [None] * n
            for i in range(n):
                sex2[p[i]] = sexes[i]
            a, b = endpoints("u", e, sexes, (0, n - 1)), endpoints("u", f, sex2, (p[0], p[n - 1]))
            self.assertEqual([(u, (p[x], p[y])) for u, (x, y) in a[0]], b[0])
            self.assertEqual(L.solve(e, (0, n - 1), RULES), L.solve(f, (p[0], p[n - 1]), RULES))


class Parity(unittest.TestCase):
    """Cache on and off over two ordered slot pairs with reused question names; the kit's own second-question function; both gates."""
    def test_cache(self):
        rng = random.Random(3)
        def world(seed):
            r = random.Random(seed)
            return {f"q{i}": Donor(f"q{i}", f"r{i}", tuple(r.choice((None, "x", "y", "z")) if r.random() < .3 else f"{w[i % 2]}" if i % 3 else "".join(w) for w in W), tuple(frozenset({0, 1} if i % 3 == 0 else {i % 2}) for _ in W)) for i in range(7)}
        shared = [Desk(W, world(s), lambda u: []) for s in (1, 2)]
        for turn in range(2):
            for d, s in zip(shared, (1, 2)):
                for f in ("q0", "q3"):
                    for z in sorted(set(d.standard[f].ans) - {None}):
                        for spent in (frozenset(), frozenset({"r1"})):
                            bank = [u for u in d.standard if u != f]
                            got = d.again(d.standard[f], z, bank, (0, 1), spent)
                            Desk.earns.__defaults__[0].clear()
                            cold = Desk(W, world(s), lambda u: []).again(world(s)[f], z, bank, (0, 1), spent)
                            self.assertEqual(got, cold)
                            pick = second(W, d.standard[f], z, [d.standard[u] for u in bank], (0, 1), spent)
                            self.assertEqual(got[0][0]["uid"] if got[0] else None, pick and pick.uid)
        for _ in range(300):
            d = shared[rng.randrange(2)]
            u, v = rng.sample(sorted(d.standard), 2)
            obs = [(u, rng.choice(d.standard[u].ans) or "x"), (v, rng.choice(d.standard[v].ans) or "y")]
            s = bridge(("abc", "pqr"), list(d.standard.values())).state(obs)
            r = gate(W, [(d.standard[x], a) for x, a in obs])
            self.assertEqual((s["rules"], set(s["alive"])), (r[0], set(r[2])))


class Group6(Base):
    """Two wrong slots, one of them never challenged. Nothing but the lack of a refutation speaks for the second value."""
    def rules(self, receipts, asked, held=frozenset()):
        from policy18 import commit, spare_only
        obs = [Obs(D[u], "TERM", t, "receipt") for u, t in receipts] + [Obs(D[u], "TERM", t, "challenge") for u, t in asked]
        v = view(W, obs)
        return spare_only(v, v["candidate"]), commit(W, obs, v["flags"], held)[0], v

    def test_unchallenged_wrong_slot(self):
        lie = [("A", T("ap")), ("B", T("ap"))]                                # the truth is b, q; both receipts are false
        e, g, v = self.rules(lie, [("P0", T("b"))])
        self.assertEqual(v["flags"], {0: "EXCLUDED", 1: "UNRESOLVED"})
        self.assertEqual(e, {1: "p"})                                          # the rule "not refuted, so keep it" fails here
        self.assertEqual(g, {})                                                # the commit rule does not
        e, g, _ = self.rules(lie, [("P0", T("b")), ("V0", T("b"))])
        self.assertEqual((e, g), ({0: "b", 1: "p"}, {}))

    def test_commit_rule_can_say_yes(self):
        good = [("A", T("ap")), ("B", T("ap"))]
        self.assertEqual(self.rules(good, [])[1], {0: "a", 1: "p"})
        self.assertEqual(self.rules(good, [("P0", T("a"))])[1], {0: "a", 1: "p"})
        self.assertEqual(self.rules(good, [], {"f-A"})[1], {})                  # one of the two stories is itself in doubt


class Group7(unittest.TestCase):
    """The readout arms on small graphs in the real vocabulary."""
    def setUp(self):
        self.sex = sorted({s for _, s in L.words.values()})
        self.t = next(t for t in sorted(L.inverse) if L.inverse[t] != t and all((x, s) in L.word_of for x in (t, L.inverse[t]) for s in self.sex))
        a, b = self.sex
        self.there, self.back, self.odd = L.word_of[self.t, b], L.word_of[L.inverse[self.t], a], L.word_of[L.inverse[self.t], b]        # person 0 has form a, person 1 form b

    def scores(self, **more):
        x = [[[-5.0] * len(SCORE_ORDER) for _ in range(2)] for _ in range(2)]
        for (i, j, w), v in more["at"].items():
            x[i][j][SCORE_ORDER.index(w)] = v
        return x

    def test_joint_pair(self):
        J = lambda at, typed=True: joint(self.scores(at=at), SCORE_ORDER, L.words, L.inverse, self.sex, typed)
        both = sorted([(0, 1, self.there), (1, 0, self.back)])
        self.assertEqual(J({(0, 1, self.there): 2.0, (1, 0, self.back): -1.0}), both)       # a missing partner comes back when the pair as a whole is likely
        self.assertEqual(J({(0, 1, self.there): 1.0, (1, 0, self.back): -2.0}), [])         # and a lone link goes when it is not
        self.assertEqual(J({(0, 1, self.there): 1.0, (1, 0, self.back): -1.0}), [])         # a tie with no link gives no link
        at = {(0, 1, self.there): 2.0, (1, 0, self.back): -1.5, (1, 0, self.odd): 1.0}
        self.assertEqual((J(at), J(at, False)), (both, sorted([(0, 1, self.there), (1, 0, self.odd)])))

    def test_solver_shortcut_equals_full_solution(self):
        rng, ws = random.Random(9), sorted(L.words)
        for trial in range(40):
            sex = [rng.choice(self.sex) for _ in range(6)]
            fit = lambda j: rng.choice([w for w in ws if L.words[w][1] == sex[j]])
            e = {(i, j): fit(j) for i, j in [(k, k + 1) for k in range(5)] + [(k + 1, k) for k in range(5)] + [(1, 4)]}
            s = Story([(a, b, w) for (a, b), w in e.items()], [dict(anchor=rng.randrange(3), slot=0, score=rng.random()) for _ in e], (0, 5), sex, None, None, None)
            p = tuple(rng.sample(range(len(L.slots)), 2))
            f, r = Solver(L, s, p, L.partial(p)), Reader(s, L.words, L.inverse)
            for _ in range(4):
                rules = {j: rng.choice(sorted(L.inverse)) for j in range(2) if rng.random() < .7}
                for g in r.g.values():
                    self.assertEqual(f(g, rules), L.solve(g, (0, 5), L.table(p, rules)))


if __name__ == "__main__":
    unittest.main(verbosity=1)
