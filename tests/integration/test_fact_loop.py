# SPDX-License-Identifier: MIT
"""Graph-only checks of the reader bridge and the question loop, on invented relations.

Readings here come from an explicit FixtureReader. Nothing in this file measures ERGT.
"""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from adapters.readers.world_bridge import relations, store_reading
from core.orchestration.composition import answer, learn_rule, question, rules
from core.orchestration.reader import Binding, ErgtReader, FixtureReader, ReadResult, Reading, Region
from core.orchestration.world import Key, World

ROOT = Path(__file__).resolve().parents[2]
ME, SCOPE = "owner", "plant-a"
# Invented domain. The hidden table belongs to the local verifier, not to the graph.
HIDDEN = {("feeds", "drains"): "bypasses", ("cools", "feeds"): "chills"}
VOCAB = {"feeds", "drains", "cools", "bypasses", "chills"}
CHECK_CASE = {("feeds", "drains"): "bench-1", ("cools", "feeds"): "bench-2"}


def region(name, triples):
    """One sentence per relation, with spans that index the text."""
    text, bindings = "", []
    for h, r, t in triples:
        s = f"{h} {r} {t}. "
        bindings.append(Binding(h, t, r, (len(text), len(text) + len(s) - 1)))
        text += s
    return Region(name, text, "invented_relations"), tuple(bindings)


def load(world, name, triples, scope=SCOPE, support=True, **extra):
    reg, bindings = region(name, triples)
    result = FixtureReader({reg.digest: Reading(name, bindings, **extra)}).read(reg)
    stored = store_reading(world, ME, scope, reg, result)
    if support:
        for i, key in enumerate(stored.keys):
            seen = Key(ME, "inspector", "novoxpert.check/1", f"{name}/{i}", 1)
            world.admit(seen, "observation", scope, {"confirmed": key.text},
                        {"provider": "local-verifier"}, "supported")
            world.promote(key, seen)
    return stored


def ask(world, start, goal, scope=SCOPE):
    return answer(relations(world, ME, scope), rules(world, ME, scope), start, goal)


NOVEL = [("p1", "feeds", "p2"), ("p2", "drains", "p3")]          # not the bench case
OTHER = [("q1", "cools", "q2"), ("q2", "feeds", "q3")]


class FactLoop(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.path = Path(self.tmp.name) / "world.sqlite3"
        self.world = World(self.path)
        load(self.world, "novel", NOVEL)
        load(self.world, "other", OTHER)
        learn_rule(self.world, ME, SCOPE, ("cools", "feeds"), "chills", {"case": "bench-2"}, "bench")

    def tearDown(self):
        self.world.close()
        self.tmp.cleanup()

    def gap(self):
        return question(relations(self.world, ME, SCOPE), rules(self.world, ME, SCOPE),
                        VOCAB, "p1", "p3", CHECK_CASE)

    def teach(self, scope=SCOPE):
        q = self.gap()
        return learn_rule(self.world, ME, scope, q["missing"], HIDDEN[q["missing"]],
                          {"case": q["check"], "predicted": q["predicted_answer"]}, "bench")

    def test_the_failed_derivation_names_the_question(self):
        self.assertEqual(ask(self.world, "p1", "p3").status, "missing")
        q = self.gap()
        self.assertEqual((q["origin"], q["missing"], q["check"]), ("graph", ("feeds", "drains"), "bench-1"))
        self.assertEqual(q["predicted_answer"], {v: v for v in VOCAB})     # rivals disagree before the check
        self.assertIsNone(question([], {}, VOCAB, "p1", "p3", CHECK_CASE))

    def test_one_checked_rule_changes_a_novel_answer_and_withdraws(self):
        before, other = ask(self.world, "p1", "p3"), ask(self.world, "q1", "q3")
        digest = self.world.state_digest(ME, SCOPE)
        self.assertEqual((before.status, other.relation), ("missing", "chills"))
        rule = self.teach()
        after = ask(self.world, "p1", "p3")
        self.assertEqual((after.status, after.relation), ("answered", "bypasses"))
        self.assertIn(rule.text, after.used)
        self.assertEqual(ask(self.world, "q1", "q3"), other)
        code = ("import json,sys;from core.orchestration.world import World;"
                "from tests.integration.test_fact_loop import ask;"
                "w=World(sys.argv[1]);a=ask(w,'p1','p3');print(json.dumps([a.status,a.relation,list(a.used)]))")
        run = subprocess.run([sys.executable, "-B", "-c", code, str(self.path)], cwd=ROOT,
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(json.loads(run.stdout), ["answered", "bypasses", list(after.used)], run.stderr)
        self.world.withdraw(ME, rule.store, rule.store + "/" + rule.record, rule.revision)
        self.assertEqual(ask(self.world, "p1", "p3"), before)
        self.assertEqual(ask(self.world, "q1", "q3"), other)
        # A copy of the withdrawn rule cannot come back.
        self.assertEqual(self.world.admit(rule, "lesson", SCOPE, {"compose": ["feeds", "drains"], "result": "bypasses"},
                                          {"provider": "peer"}).outcome, "withdrawn")
        self.assertNotEqual(self.world.state_digest(ME, SCOPE), digest)    # the check itself stays on record

    def test_wrong_scope_and_unrelated_rules_change_nothing(self):
        before = ask(self.world, "p1", "p3")
        self.teach(scope="plant-b")
        learn_rule(self.world, ME, SCOPE, ("drains", "cools"), "chills", {"case": "bench-3"}, "bench")
        self.assertEqual(ask(self.world, "p1", "p3"), before)

    def test_a_changed_fact_changes_the_answer(self):
        self.teach()
        old = next(k for h, r, t, k in relations(self.world, ME, SCOPE) if h == "p2")
        owner, store, _, record, revision = json.loads(old)
        self.world.withdraw(owner, store, store + "/" + record, revision)
        self.assertNotEqual(ask(self.world, "p1", "p3").status, "answered")
        load(self.world, "novel-2", [("p2", "feeds", "p3")])
        self.assertEqual(ask(self.world, "p1", "p3").missing, (("feeds", "feeds"),))

    def test_clean_rebuild_gives_the_same_state(self):
        rule = self.teach()
        self.world.withdraw(ME, rule.store, rule.store + "/" + rule.record, 1)
        self.teach_result = ask(self.world, "p1", "p3")
        with World(Path(self.tmp.name) / "again.sqlite3") as again:
            load(again, "novel", NOVEL)
            load(again, "other", OTHER)
            learn_rule(again, ME, SCOPE, ("cools", "feeds"), "chills", {"case": "bench-2"}, "bench")
            self.assertEqual(ask(again, "p1", "p3"), self.teach_result)
            self.assertEqual(relations(again, ME, SCOPE), relations(self.world, ME, SCOPE))
            self.assertEqual(rules(again, ME, SCOPE), rules(self.world, ME, SCOPE))

    def test_two_different_supported_answers_are_a_conflict(self):
        self.teach()
        load(self.world, "rival", [("p1", "cools", "p4"), ("p4", "feeds", "p3")])
        self.assertEqual(ask(self.world, "p1", "p3").status, "conflict")


class Bridge(unittest.TestCase):
    def setUp(self):
        self.world = World(":memory:")
        self.addCleanup(self.world.close)

    def test_direct_output_and_normalized_graph_agree(self):
        reg, bindings = region("s", NOVEL + OTHER)
        store_reading(self.world, ME, SCOPE, reg, ReadResult("ergt", "proposed", "r", "stub/1", "sha256:x", Reading("s", bindings)))
        rows = relations(self.world, ME, SCOPE, supported_only=False)
        self.assertEqual({r[:3] for r in rows}, {(b.head, b.relation, b.tail) for b in bindings})
        self.assertEqual(relations(self.world, ME, SCOPE), [])                 # proposals decide nothing
        record = self.world.project(ME, SCOPE)["records"][0]
        self.assertIsNone(record["payload"]["score"])
        self.assertTrue(record["origin"].startswith("ergt:stub/1"))

    def test_disagreement_is_kept_and_cannot_decide(self):
        reg, bindings = region("s", NOVEL)
        rival = (Binding("p1", "p9", "feeds", bindings[0].span),)
        load(self.world, "s", NOVEL, alternatives=(rival,), unresolved=("mention:p9",))
        self.assertEqual([r[0] for r in relations(self.world, ME, SCOPE)], ["p2"])
        payloads = [r["payload"] for r in self.world.project(ME, SCOPE)["records"] if "head" in r["payload"]]
        self.assertEqual({p["tail"] for p in payloads if p["contested"]}, {"p2", "p9"})

    def test_missing_reader_stores_nothing(self):
        reg, _ = region("s", NOVEL)
        stored = store_reading(self.world, ME, SCOPE, reg, ErgtReader(environ={}).read(reg))
        self.assertEqual((stored.provider, stored.status, stored.reason, stored.keys),
                         ("unavailable", "unavailable", "not_configured", ()))
        self.assertEqual(self.world.counts()["records"], 0)

    def test_provider_label_is_never_changed(self):
        load(self.world, "s", NOVEL)
        self.assertTrue(all(json.loads(r[3])[1].startswith("fixture:") for r in relations(self.world, ME, SCOPE)))


if __name__ == "__main__":
    unittest.main()
