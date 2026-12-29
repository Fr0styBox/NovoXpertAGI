# SPDX-License-Identifier: MIT
"""Confirm, teach, ask and withdraw from the command line, one new process per command.

The stub worker of test_real_read stands in for a local install. Stories, relations and
rules are invented. Nothing here runs or measures ERGT.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from applications.cli import v3
from core.orchestration.reader import ENTRY, ENV, ENV_PYTHON
from core.orchestration.world import World
sys.path.insert(0, str(Path(__file__).parent))
from test_real_read import WORKER, reply  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ONE = [("Ava", "brother", "Ben"), ("Ben", "daughter", "Cleo")]
TWO = [("Gina", "brother", "Hugo"), ("Hugo", "daughter", "Iris")]      # other people, same pattern
OTHER = [("Dan", "mother", "Eva"), ("Eva", "father", "Fred")]          # needs another rule
NIECE = ("--rule", "brother", "daughter", "niece")


class GraphCommands(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "home"
        self.home.mkdir()
        (self.home / ENTRY).write_text(WORKER, encoding="utf-8")
        self.world = str(Path(tmp.name) / "world.sqlite3")

    def cli(self, op, *args, code=0, reader=False):
        """A new process each time, so every step follows a restart. No reader unless asked."""
        env = {k: v for k, v in os.environ.items() if k not in (ENV, ENV_PYTHON)}
        if reader:
            env[ENV] = str(self.home)
        run = subprocess.run([sys.executable, "-B", str(ROOT / "applications/cli/v3.py"), op, *args,
                              "--world", self.world], capture_output=True, text=True, timeout=60, env=env)
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        return json.loads(run.stdout) if run.stdout else None

    def read(self, name, edges, **extra):
        (self.home / "reply.json").write_text(json.dumps(reply(edges=edges, **extra)), encoding="utf-8")
        return self.cli("read", "kinship_text", "--text", "Story " + name, "--source", name, reader=True)

    def confirm(self, name, edges, by="Mina"):
        return [self.cli("confirm", "--source", name, "--relation", *e, "--by", by) for e in edges]

    def ask(self, *people, **options):
        extra = [x for k, v in options.items() for x in ("--" + k, v)]
        return self.cli("ask", "--question", *people, *extra)

    def direct(self, op, **fields):
        return v3.handle({"v": 1, "op": op, "world": self.world, **fields}, {})

    def test_the_whole_sequence(self):
        for name, edges in (("one", ONE), ("two", TWO), ("other", OTHER)):
            self.read(name, edges)
        self.cli("teach", *NIECE, "--story", "one", "--by", "Omid")
        # A rule and unconfirmed relations are not enough. Nothing is confirmed by itself.
        self.assertEqual((self.ask("Ava", "Cleo")["status"], self.ask("Ava", "Cleo")["facts"]), ("missing", []))
        self.cli("withdraw", "--rule", "brother", "daughter", "--by", "Omid")
        for name, edges in (("one", ONE), ("two", TWO), ("other", OTHER)):
            for out in self.confirm(name, edges):
                self.assertEqual((out["status"], out["confirmed_by"], out["target"]["state"]),
                                 ("confirmed", "Mina", "supported"))
        self.cli("teach", "--rule", "mother", "father", "grandfather", "--reference", "a kinship table",
                 "--by", "Omid")
        before = {q: self.ask(*q) for q in (("Ava", "Cleo"), ("Gina", "Iris"), ("Dan", "Fred"))}
        self.assertEqual(before["Gina", "Iris"]["missing"], [["brother", "daughter"]])
        self.assertEqual((before["Dan", "Fred"]["relation"], before["Dan", "Fred"]["rules"][0]["use"]),
                         ("grandfather", "general_reference"))

        taught = self.cli("teach", *NIECE, "--story", "one", "--by", "Omid")       # again, after a withdrawal
        self.assertEqual((taught["status"], taught["story"], taught["taught_by"]), ("taught", "one", "Omid"))
        own, transfer = self.ask("Ava", "Cleo"), self.ask("Gina", "Iris")
        self.assertEqual((own["relation"], own["rules"][0]["use"]), ("niece", "supplied_for_this_story"))
        self.assertEqual((transfer["status"], transfer["relation"]), ("answered", "niece"))
        self.assertEqual(transfer["rules"], [{"rule": ["brother", "daughter", "niece"], "taught_by": "Omid",
                                              "story": "one", "reference": None, "state": "provisional",
                                              "origins": [{"story": "one", "reference": None, "taught_by": "Omid"}],
                                              "use": "reused_from_another_story"}])
        self.assertEqual({(f["source"], *f["confirmed_by"]) for f in transfer["facts"]}, {("two", "Mina")})
        self.assertEqual(self.ask("Dan", "Fred"), before["Dan", "Fred"])                    # unrelated
        self.assertEqual(self.ask("Gina", "Iris"), transfer)                                # restart

        gone = self.cli("withdraw", "--rule", "brother", "daughter", "--by", "Sara", "--note", "wrong")
        self.assertEqual((gone["status"], gone["withdrawn_by"], gone["target"]["taught_by"]),
                         ("withdrawn", "Sara", "Omid"))
        self.assertEqual({q: self.ask(*q) for q in before}, before)
        with World(self.world) as w:
            notes = [r["payload"] for r in w.project(v3.OWNER, v3.GRAPH_SCOPE)["records"]
                     if r["kind"] == "objection"]
        self.assertEqual({(n["withdrawn_by"], n["note"]) for n in notes}, {("Omid", None), ("Sara", "wrong")})
        self.assertEqual(len(notes), 4)                                     # each time the rule and its teaching

    def test_wrong_scope_changes_nothing(self):
        for name, edges in (("one", ONE), ("two", TWO)):
            self.read(name, edges)
            self.confirm(name, edges)
        before = self.ask("Gina", "Iris")
        out = self.cli("teach", *NIECE, "--story", "one", "--by", "Omid", "--scope", "elsewhere", code=1)
        self.assertEqual(out["reason"], "unknown_story")                   # that scope holds no story
        self.cli("teach", *NIECE, "--reference", "a table", "--by", "Omid", "--scope", "elsewhere")
        self.assertEqual(self.ask("Gina", "Iris"), before)
        self.assertEqual(self.ask("Gina", "Iris", scope="elsewhere")["status"], "missing")
        for op, args in (("confirm", ("--relation", *ONE[0])), ("withdraw", ("--relation", *ONE[0]))):
            self.assertEqual(self.cli(op, *args, "--by", "Mina", "--scope", "elsewhere", code=1)["reason"], "not_found")

    def test_one_relation_is_confirmed_at_a_time_and_can_be_withdrawn(self):
        self.read("one", ONE)
        self.cli("teach", *NIECE, "--story", "one", "--by", "Omid")
        before = self.ask("Ava", "Cleo")
        self.confirm("one", ONE[:1])
        self.assertEqual(self.ask("Ava", "Cleo"), before)                  # The second one is still open.
        self.confirm("one", ONE[1:])
        self.assertEqual(self.ask("Ava", "Cleo")["relation"], "niece")
        self.assertEqual(self.confirm("one", ONE[:1])[0]["status"], "already_confirmed")
        self.confirm("one", ONE[:1], by="Reza")
        self.assertEqual({tuple(f["relation"]): f["confirmed_by"] for f in self.ask("Ava", "Cleo")["facts"]},
                         {ONE[0]: ["Mina", "Reza"], ONE[1]: ["Mina"]})
        self.cli("withdraw", "--relation", *ONE[1], "--by", "Mina")
        self.assertEqual(self.ask("Ava", "Cleo"), before)
        self.read("one", ONE)                                              # Reading again does not undo it.
        self.assertEqual(self.ask("Ava", "Cleo"), before)

    def test_the_same_story_under_another_name_is_no_reuse(self):
        for name in ("one", "copy"):
            self.read(name, ONE)
            self.confirm(name, ONE)
        self.cli("teach", *NIECE, "--story", "one", "--by", "Omid")
        out = self.ask("Ava", "Cleo", source="copy")
        self.assertEqual(({f["source"] for f in out["facts"]}, out["rules"][0]["use"]),
                         ({"copy"}, "supplied_for_this_story"))

    def test_several_records_need_a_choice(self):
        for name in ("one", "copy"):
            self.read(name, ONE)
        out = self.direct("confirm", relation=list(ONE[0]), by="Mina")
        self.assertEqual((out["ok"], out["reason"], len(out["candidates"])), (False, "several_records", 2))
        done = self.direct("confirm", relation=list(ONE[0]), by="Mina", record=out["candidates"][0]["record"])
        self.assertEqual(done["status"], "confirmed")

    def test_a_contested_relation_cannot_be_confirmed(self):
        body = reply(edges=ONE)
        body["reading"]["alternatives"] = [[{"head": "Ava", "relation": "brother", "tail": "Cleo", "span": [0, 5]}]]
        self.read("one", ONE, reading=body["reading"])
        out = self.direct("confirm", relation=list(ONE[0]), by="Mina")
        self.assertEqual((out["ok"], out["reason"]), (False, "contested"))

    def test_a_live_rule_is_never_replaced_silently(self):
        self.read("one", ONE)
        self.read("two", TWO)
        teach = dict(rule=["brother", "daughter", "niece"], story="one", by="Omid")
        self.assertEqual(self.direct("teach", **teach)["status"], "taught")
        again = self.direct("teach", **dict(teach, story="two", by="Sara"))
        self.assertEqual((again["status"], again["story"], again["taught_by"]), ("taught", "two", "Sara"))
        self.assertEqual(self.direct("teach", **teach)["status"], "already_taught")
        other = self.direct("teach", **dict(teach, rule=["brother", "daughter", "nephew"]))
        self.assertEqual((other["ok"], other["reason"], other["stored"]["story"]),
                         (False, "another_rule_is_stored", "one"))
        self.direct("withdraw", rule=["brother", "daughter"], by="Omid")
        self.assertEqual(self.direct("withdraw", rule=["brother", "daughter"], by="Omid")["reason"], "not_found")
        self.assertEqual(self.direct("teach", **dict(teach, rule=["brother", "daughter", "nephew"]))["status"], "taught")

    def test_an_interrupted_command_can_be_repeated(self):
        self.read("one", ONE)
        ops = (("confirm", dict(relation=list(ONE[0]), by="Mina"), "promote", "confirmed"),
               ("teach", dict(rule=["brother", "daughter", "niece"], story="one", by="Omid"), "admit_evidence", "taught"),
               ("withdraw", dict(rule=["brother", "daughter"], by="Omid"), "withdraw", "withdrawn"))
        for op, fields, step, status in ops:
            with self.subTest(op=op):
                with mock.patch.object(World, step, side_effect=KeyboardInterrupt), \
                        self.assertRaises(KeyboardInterrupt):
                    self.direct(op, **fields)
                self.assertIn(self.direct(op, **fields)["status"], (status, "already_" + status))
        with World(self.world) as w:
            self.assertEqual(w.counts()["quarantine"], 0)

    def test_malformed_requests_and_missing_names_are_refused(self):
        self.assertEqual(self.direct("ask", question=["Ava", "Cleo"])["reason"], "world_missing")
        self.assertFalse(Path(self.world).exists())                        # Asking creates nothing.
        self.read("one", ONE)
        rule, edge = ["brother", "daughter", "niece"], list(ONE[0])
        for op, bad in (("confirm", {"relation": edge}), ("confirm", {"relation": edge, "by": " "}),
                        ("confirm", {"by": "M"}), ("confirm", {"relation": edge[:2], "by": "M"}),
                        ("teach", {"rule": rule, "by": "M"}), ("teach", {"rule": rule, "story": "one"}),
                        ("teach", {"rule": rule, "by": "M", "story": "one", "reference": "x"}),
                        ("teach", {"rule": ["a/b", "c", "d"], "by": "M", "story": "one"}),
                        ("teach", {"by": "M", "story": "one"}), ("ask", {"question": ["Ava"]}), ("ask", {}),
                        ("ask", {"question": ["Ava", "Ava"]}), ("ask", {"question": ["Ava", "Ben"], "reader": "fixture"}),
                        ("withdraw", {"by": "M"}), ("withdraw", {"by": "M", "rule": rule[:2], "relation": edge}),
                        ("withdraw", {"by": "M", "rule": rule[:2], "source": "one"}),
                        ("withdraw", {"rule": rule[:2]}), ("ask", {"question": ["Ava", "Ben"], "world": "w.sqlite3"})):
            with self.subTest(op=op, bad=bad), self.assertRaises(ValueError):
                self.direct(op, **bad)
        self.cli("teach", *NIECE, "--story", "one", code=2)                # no --by
        self.cli("confirm", "--relation", *ONE[0], code=2)

    def test_a_file_that_is_no_journal_is_refused(self):
        Path(self.world).write_text("not a database, only text that is long enough to be read as one")
        self.assertEqual(self.direct("ask", question=["Ava", "Cleo"])["reason"], "world_unusable")


if __name__ == "__main__":
    unittest.main()
