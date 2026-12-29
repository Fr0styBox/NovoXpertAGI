# SPDX-License-Identifier: MIT
"""Draft the one missing question from the command line, one new process per draft.

A stub worker stands in for a local install. Stories, people and rules are invented.
Nothing here runs or measures ERGT.
"""
import json
from pathlib import Path
import sys
import unittest

from applications.cli import v3
from core.orchestration.world import World
sys.path.insert(0, str(Path(__file__).parent))
import test_graph_commands as base  # noqa: E402
from test_real_read import reply  # noqa: E402

ASKED = [("Dan", "mother", "Eva"), ("Eva", "father", "Fred")]
SAME = [("Lena", "mother", "Mary"), ("Mary", "father", "Omar")]            # other people, same pattern
CHAIN = [("Dan", "mother", "Eva"), ("Eva", "father", "Fred"), ("Fred", "brother", "Gil")]
PAIR = ["mother", "father"]


class DraftCommand(unittest.TestCase):
    setUp, cli, direct = (getattr(base.GraphCommands, name) for name in ("setUp", "cli", "direct"))

    def read(self, name, edges, text=None):
        (self.home / "reply.json").write_text(json.dumps(reply(edges=edges)), encoding="utf-8")
        out = v3.handle({"v": 1, "op": "read", "task": "kinship_text", "text": text or "Story " + name,
                         "source": name, "world": self.world}, {v3.ENV: str(self.home)})
        self.assertTrue(out["ok"], out)

    def confirm(self, name, edges):
        for edge in edges:
            self.assertTrue(self.direct("confirm", relation=list(edge), source=name, by="Mina")["ok"])

    def story(self, name, edges, text=None):
        self.read(name, edges, text)
        self.confirm(name, edges)

    def teach(self, *rule):
        self.assertTrue(self.direct("teach", rule=list(rule), reference="a table", by="Omid")["ok"])

    def draft(self, *people, **options):
        """Every draft in this file also proves that the journal keeps its bytes."""
        before = Path(self.world).read_bytes()
        extra = [x for k, v in options.items() for x in ("--" + k, v)]
        out = self.cli("draft", "--question", *people, *extra)
        self.assertEqual(Path(self.world).read_bytes(), before)
        self.assertEqual([p.name for p in Path(self.world).parent.glob("world.sqlite3*")], ["world.sqlite3"])
        return out

    def test_one_missing_rule(self):
        self.story("asked", ASKED)
        self.story("same", SAME)
        self.teach("brother", "daughter", "niece")
        names = ["brother", "daughter", "father", "mother", "niece"]
        self.assertEqual(self.draft("Dan", "Fred"), {
            "v": 1, "op": "draft", "scope": "kinship_text", "ok": True, "status": "drafted",
            "question": ["Dan", "Fred"], "source": None, "missing_rule": PAIR,
            "ask": "What is the father of a mother?",
            "rivals": [{"result": n, "final_answer": n} for n in names], "rivals_complete": False,
            "could_settle": {"story": "same", "people": ["Lena", "Omar"]},
            "most_frequent": {"missing_rule": PAIR, "stories": 2}})

    def test_a_rival_shows_what_it_makes_of_the_final_answer(self):
        self.story("asked", CHAIN)
        self.story("same", SAME)
        self.teach("father", "brother", "uncle")
        self.teach("mother", "uncle", "great-uncle")
        self.teach("grandfather", "brother", "great-uncle")
        self.assertEqual(self.direct("ask", question=["Dan", "Gil"])["relation"], "great-uncle")
        self.direct("withdraw", rule=["mother", "uncle"], by="Omid")
        out = self.draft("Dan", "Gil")
        self.assertEqual((out["status"], out["missing_rule"]), ("drafted", PAIR))
        said = {r["result"]: r["final_answer"] for r in out["rivals"]}
        self.assertEqual(said["grandfather"], "great-uncle")
        self.assertEqual(said["mother"], None)                 # this rival leaves the question open

    def test_two_missing_rules_give_no_rivals(self):
        self.story("asked", CHAIN)
        for n in range(2):
            self.story(f"other{n}", [(f"P{n}", "father", f"Q{n}"), (f"Q{n}", "brother", f"R{n}")])
        out = self.draft("Dan", "Gil")
        self.assertEqual((out["status"], out["reason"]), ("no_single_rule", "several_rules_needed"))
        self.assertEqual(out["missing_rules"], [["father", "brother"], PAIR])
        self.assertEqual(out["most_frequent"], {"missing_rule": ["father", "brother"], "stories": 3})
        self.assertFalse({"rivals", "missing_rule", "could_settle", "ask"} & set(out))

    def test_people_without_a_path_need_a_relation_and_not_a_rule(self):
        self.story("asked", ASKED)
        out = self.draft("Fred", "Dan")
        self.assertEqual((out["status"], out["reason"], out["missing_rules"], out["most_frequent"]),
                         ("no_single_rule", "no_path", [], None))

    def test_no_stored_story_can_settle_it(self):
        self.story("asked", ASKED)
        self.story("reversed", [("Pia", "father", "Quin"), ("Quin", "mother", "Rosa")])
        out = self.draft("Dan", "Fred")
        self.assertEqual((out["status"], out["missing_rule"], out["could_settle"], out["reason"]),
                         ("drafted", PAIR, None, "no_story_can_settle"))
        self.assertTrue(out["rivals"])

    def test_two_stories_together_are_not_a_story_that_can_settle_it(self):
        self.story("asked", ASKED)
        self.story("half", SAME[:1])
        self.story("rest", SAME[1:])
        out = self.draft("Dan", "Fred")
        self.assertEqual((out["could_settle"], out["most_frequent"]["stories"]), (None, 1))

    def test_an_unconfirmed_reading_does_not_count(self):
        self.story("asked", ASKED)
        self.read("same", SAME)
        self.confirm("same", SAME[:1])
        out = self.draft("Dan", "Fred")
        self.assertEqual((out["could_settle"], out["most_frequent"]["stories"]), (None, 1))
        self.confirm("same", SAME[1:])
        out = self.draft("Dan", "Fred")
        self.assertEqual((out["could_settle"]["story"], out["most_frequent"]["stories"]), ("same", 2))

    def test_a_renamed_copy_is_not_offered_and_not_counted(self):
        self.story("asked", ASKED, "The first story.")
        self.story("a copy", ASKED, "The  first\nstory. ")
        for options in ({}, {"source": "asked"}, {"source": "a copy"}):
            with self.subTest(options=options):
                out = self.draft("Dan", "Fred", **options)
                self.assertEqual((out["could_settle"], out["most_frequent"]["stories"]), (None, 1))

    def test_a_reworded_copy_about_the_same_people_is_not_offered(self):
        self.story("asked", ASKED)
        self.story("reworded", ASKED, "Another wording.")
        out = self.draft("Dan", "Fred", source="asked")
        self.assertEqual((out["could_settle"], out["most_frequent"]["stories"]), (None, 2))

    def test_a_withdrawn_story_is_not_offered(self):
        self.story("asked", ASKED)
        self.story("same", SAME, "Same words.")
        self.story("renamed", SAME, "Same  words.")
        self.assertIsNotNone(self.draft("Dan", "Fred")["could_settle"])
        self.direct("withdraw", story="same", by="Sara")
        out = self.draft("Dan", "Fred")
        self.assertEqual((out["could_settle"], out["reason"], out["most_frequent"]["stories"]),
                         (None, "no_story_can_settle", 1))

    def test_an_answer_or_contradictory_rules_draft_nothing(self):
        self.story("asked", CHAIN)
        self.teach("mother", "father", "grandfather")
        self.assertEqual(self.draft("Dan", "Fred"), {
            "v": 1, "op": "draft", "scope": "kinship_text", "ok": True, "status": "already_answered",
            "question": ["Dan", "Fred"], "source": None})
        self.teach("grandfather", "brother", "great-uncle")
        self.teach("father", "brother", "uncle")
        self.teach("mother", "uncle", "cousin")                # the other bracketing now disagrees
        self.assertEqual(self.direct("ask", question=["Dan", "Gil"])["status"], "conflict")
        out = self.draft("Dan", "Gil")
        self.assertEqual((out["status"], "rivals" in out), ("conflict", False))

    def rival(self, *rule, story="same"):
        """Another result for a pair, from another person and another origin."""
        self.assertTrue(self.direct("teach", rule=list(rule), story=story, by="Sara")["ok"])

    def test_draft_and_ask_agree_when_two_results_stand_beside_each_other(self):
        self.story("asked", CHAIN)
        self.story("same", SAME)
        self.teach("mother", "father", "grandfather")
        self.rival("mother", "father", "uncle")
        self.teach("grandfather", "brother", "great-uncle")    # only one of the two results leads anywhere
        self.assertEqual(self.direct("ask", question=["Dan", "Gil"])["status"], "conflict")
        out = self.draft("Dan", "Gil")
        self.assertEqual((out["status"], "rivals" in out), ("conflict", False))

    def test_no_rule_is_drafted_on_top_of_two_unsettled_results(self):
        self.story("asked", CHAIN)
        self.story("same", SAME)
        self.teach("mother", "father", "grandfather")
        self.rival("mother", "father", "uncle")
        out = self.draft("Dan", "Gil")
        self.assertEqual((out["status"], out["reason"]), ("no_single_rule", "conflicting_rules"))
        self.teach("grandfather", "brother", "great-uncle")    # and indeed, a further rule gives no answer
        self.assertEqual(self.direct("ask", question=["Dan", "Gil"])["status"], "conflict")

    def test_the_plain_choice_can_differ_from_the_drafted_one(self):
        self.story("asked", [("Dan", "aunt", "Eva"), ("Eva", "brother", "Fred"),
                             ("Dan", "mother", "Gina"), ("Gina", "father", "Fred")])
        self.story("rare", [("Hal", "aunt", "Ida"), ("Ida", "brother", "Jon")])
        self.story("same", SAME)
        self.story("again", [("Kim", "mother", "Lou"), ("Lou", "father", "Max")])
        out = self.draft("Dan", "Fred")
        self.assertEqual((out["missing_rule"], out["ask"]), (["aunt", "brother"], "What is the brother of an aunt?"))
        self.assertEqual(out["most_frequent"], {"missing_rule": PAIR, "stories": 3})

    def test_source_limits_the_question_to_one_story(self):
        self.story("asked", ASKED[:1])
        self.story("rest", ASKED[1:])
        self.story("same", SAME)
        self.assertEqual(self.draft("Dan", "Fred")["could_settle"]["story"], "same")
        out = self.draft("Dan", "Fred", source="asked")
        self.assertEqual((out["status"], out["reason"], out["source"]), ("no_single_rule", "no_path", "asked"))
        out = self.draft("Lena", "Omar", source="same")
        self.assertEqual((out["missing_rule"], out["could_settle"]), (PAIR, None))

    def test_malformed_requests_and_a_missing_journal(self):
        self.assertEqual(self.cli("draft", "--question", "Dan", "Fred", code=1)["reason"], "world_missing")
        self.assertFalse(Path(self.world).exists())
        with World(self.world):
            pass
        self.cli("draft", "--question", "Dan", "Dan", code=2)
        self.cli("draft", code=2)
        self.cli("draft", "--question", "Dan", "Fred", "--by", "Mina", code=2)
        with self.assertRaises(ValueError):
            self.direct("draft", question=["Dan", "Fred"], by="Mina")


if __name__ == "__main__":
    unittest.main()
