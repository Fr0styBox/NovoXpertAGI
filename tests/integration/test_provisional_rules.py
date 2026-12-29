# SPDX-License-Identifier: MIT
"""A rule stays provisional until a second independent origin confirms it (T37).

``cli`` starts a new process for every command, so each step of the table follows a restart. ``direct``
opens the journal again for every command. A stub worker stands in for a local install.
Stories, people and rules are invented. Nothing here runs or measures ERGT.
"""
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

from adapters.readers.origins import bind_origins
from applications.cli import v3
from core.orchestration.composition import learn_rule, rules
from core.orchestration.world import World
sys.path.insert(0, str(Path(__file__).parent))
import test_command_origins as base  # noqa: E402
from test_real_read import reply  # noqa: E402

ONE, TWO = base.ONE, base.TWO
ASKED = [("Kim", "brother", "Lee"), ("Lee", "daughter", "Mona")]      # nobody teaches on this story
PAIR = ["brother", "daughter"]
NIECE, COUSIN = [*PAIR, "niece"], [*PAIR, "cousin"]


def origin(by, story=None, reference=None):
    return {"story": story, "reference": reference, "taught_by": by}


class ProvisionalRules(unittest.TestCase):
    setUp, cli, ask, direct = (getattr(base.CommandOrigins, name) for name in ("setUp", "cli", "ask", "direct"))

    def add(self, name, text=None, edges=ONE):
        """A stored story, without a new process."""
        (self.home / "reply.json").write_text(json.dumps(reply(edges=edges)), encoding="utf-8")
        out = v3.handle({"v": 1, "op": "read", "task": "kinship_text", "text": text or "Text of " + name,
                         "source": name, "world": self.world}, {v3.ENV: str(self.home)})
        self.assertTrue(out["ok"], out)

    def story(self, name, edges, text):
        self.add(name, text, edges)
        for edge in edges:
            self.direct("confirm", relation=list(edge), source=name, by="Mina")

    def asked(self):
        self.story("asked", ASKED, "The story in question.")

    def teach(self, by, rule=NIECE, ok=True, **where):
        out = self.direct("teach", rule=rule, by=by, **where)
        self.assertEqual(out["ok"], ok, out)
        return out

    def answer(self):
        return self.direct("ask", question=["Kim", "Mona"])

    def state(self):
        """The state of the one rule used, or the status when no rule answers."""
        out = self.answer()
        return out["rules"][0]["state"] if out["rules"] else out["status"]

    def withdraw_check(self, by):
        """Withdraw what one person recorded with ``teach``, as the project owner did."""
        with World(self.world) as w:
            found = [json.loads(r["key"]) for r in w.project(v3.OWNER, v3.GRAPH_SCOPE)["records"]
                     if r["origin"] == "verifier:" + by]
            self.assertTrue(found)
            for owner, store, _, record, revision in found:
                w.withdraw(owner, store, store + "/" + record, revision)

    # The table of the task, one new process per command ------------------------------
    def stories(self):
        self.story("one", ONE, "The first story.")
        self.story("two", TWO, "Another story.")
        self.story("asked", ASKED, "A third story.")

    def run_teach(self, by, *where, rule=NIECE, code=0):
        return self.cli("teach", "--rule", *rule, *where, "--by", by, code=code)

    def rule(self):
        out = self.ask("Kim", "Mona")
        self.assertEqual((out["status"], out["relation"], len(out["rules"])), ("answered", "niece", 1))
        return out["rules"][0]

    def confirmed(self):
        self.stories()
        self.run_teach("Omid", "--story", "one")
        self.run_teach("Sara", "--story", "two")
        self.assertEqual(self.rule()["state"], "confirmed")

    def test_a_rule_taught_once_is_provisional_and_names_its_origin(self):
        self.stories()
        self.assertEqual(self.run_teach("Omid", "--story", "one")["state"], "provisional")
        rule = self.rule()
        self.assertEqual((rule["state"], rule["origins"]), ("provisional", [origin("Omid", "one")]))
        self.assertEqual((rule["taught_by"], rule["story"], rule["use"]), ("Omid", "one", "reused_from_another_story"))

    def test_a_second_origin_and_person_confirm_it(self):
        self.stories()
        self.run_teach("Omid", "--story", "one")
        out = self.run_teach("Sara", "--story", "two")
        self.assertEqual((out["status"], out["state"]), ("taught", "confirmed"))
        rule = self.rule()
        self.assertEqual((rule["state"], rule["origins"]),
                         ("confirmed", [origin("Omid", "one"), origin("Sara", "two")]))
        self.assertNotIn("contested_by", rule)
        self.assertEqual(self.ask("Gina", "Iris")["rules"][0]["use"], "supplied_for_this_story")

    def test_a_renamed_copy_is_no_second_origin(self):
        self.stories()
        self.story("renamed", ONE, "The  first\nstory. ")
        self.run_teach("Omid", "--story", "one")
        self.assertEqual(self.run_teach("Sara", "--story", "renamed")["state"], "provisional")
        self.assertEqual(self.rule()["state"], "provisional")

    def test_the_same_person_or_the_same_origin_confirms_nothing(self):
        self.stories()
        self.run_teach("Omid", "--story", "one")
        before = self.rule()
        self.assertEqual(self.run_teach("Omid", "--story", "one")["status"], "already_taught")
        self.assertEqual(self.rule(), before)
        self.assertEqual(self.run_teach("Omid", "--story", "two")["state"], "provisional")     # same person
        self.assertEqual(self.rule()["state"], "provisional")
        self.cli("withdraw", "--story", "two", "--by", "Mina")
        self.assertEqual(self.run_teach("Sara", "--story", "one")["state"], "provisional")     # same origin
        self.assertEqual(self.rule()["state"], "provisional")

    def test_another_result_is_a_conflict(self):
        self.stories()
        self.run_teach("Omid", "--story", "one")
        self.assertEqual(self.run_teach("Sara", "--story", "two", rule=COUSIN)["state"], "conflict")
        out = self.ask("Kim", "Mona")
        self.assertEqual((out["status"], out["relation"]), ("conflict", None))
        self.assertEqual({r["rule"][2]: (r["state"], r["origins"], r["rivals"]) for r in out["rules"]}, {
            "niece": ("conflict", [origin("Omid", "one")], [{"result": "cousin", "origins": [origin("Sara", "two")]}]),
            "cousin": ("conflict", [origin("Sara", "two")], [{"result": "niece", "origins": [origin("Omid", "one")]}])})
        self.cli("withdraw", "--story", "two", "--by", "Mina")
        self.assertEqual(self.rule()["state"], "provisional")

    def test_without_one_origin_it_is_provisional_again(self):
        self.confirmed()
        self.cli("withdraw", "--story", "one", "--by", "Mina")
        rule = self.rule()
        self.assertEqual((rule["state"], rule["origins"], rule["story"]), ("provisional", [origin("Sara", "two")], "two"))

    def test_without_both_origins_it_is_gone(self):
        self.confirmed()
        self.assertEqual(self.cli("withdraw", "--story", "two", "--by", "Mina")["target"]["rules_stopped"], [])
        self.assertEqual(self.cli("withdraw", "--story", "one", "--by", "Mina")["target"]["rules_stopped"], [NIECE])
        out = self.ask("Kim", "Mona")
        self.assertEqual((out["status"], out["missing"], out["rules"]), ("missing", [PAIR], []))

    def test_a_restart_changes_nothing(self):
        self.stories()
        with World(self.world) as w:                 # one open journal, against one process per command
            for by, story, state in (("Omid", "one", "provisional"), ("Sara", "two", "confirmed")):
                v3._teach(w, v3.GRAPH_SCOPE, {"rule": NIECE, "by": by, "story": story})
                same = v3._ask(w, v3.GRAPH_SCOPE, {"question": ["Kim", "Mona"]})
                self.assertEqual(same["rules"][0]["state"], state)
                again = self.ask("Kim", "Mona")
                self.assertEqual({k: again[k] for k in same}, same)
            before = w.state_digest(v3.OWNER), w.generation
        self.ask("Kim", "Mona")
        with World(self.world) as w:                 # and asking writes nothing
            self.assertEqual((w.state_digest(v3.OWNER), w.generation), before)

    def test_a_teaching_without_its_check_no_longer_counts(self):
        for first, second, left in (("Omid", "Sara", "two"), ("Sara", "Omid", "one")):
            with self.subTest(first=first):
                self.setUp()
                self.confirmed()
                self.withdraw_check(first)
                rule = self.rule()
                self.assertEqual((rule["state"], rule["origins"]), ("provisional", [origin(second, left)]))
                self.withdraw_check(second)
                self.assertEqual(self.ask("Kim", "Mona")["status"], "missing")
                self.assertEqual(self.run_teach(first, "--story", "one")["state"], "provisional")

    # The answers of the project owner --------------------------------------------------
    def test_a_story_without_a_text_digest_never_confirms(self):
        self.stories()
        with mock.patch("adapters.readers.world_bridge._text_digest", return_value=None):
            self.add("old", "The first story.")
            self.add("old copy", "The first story.")
        self.run_teach("Omid", "--story", "old")
        self.assertEqual(self.run_teach("Sara", "--story", "old copy")["state"], "provisional")
        self.assertEqual(self.run_teach("Reza", "--story", "one")["state"], "provisional")
        self.assertEqual(self.rule()["state"], "provisional")
        self.assertEqual(self.run_teach("Nima", "--story", "two")["state"], "confirmed")       # one and two

    def test_one_other_result_contests_a_confirmed_rule_and_does_not_silence_it(self):
        self.confirmed()
        self.story("three", ONE, "A fourth story.")
        self.story("four", ONE, "A fifth story.")
        self.assertEqual(self.run_teach("Reza", "--story", "three", rule=COUSIN)["state"], "contested")
        rule = self.rule()
        self.assertEqual((rule["state"], rule["contested_by"]),
                         ("confirmed", [{"result": "cousin", "origins": [origin("Reza", "three")]}]))
        self.assertNotIn("rivals", rule)
        self.assertEqual(self.run_teach("Nima", "--story", "four", rule=COUSIN)["state"], "conflict")
        out = self.ask("Kim", "Mona")                                     # now both are confirmed
        self.assertEqual((out["status"], {r["state"] for r in out["rules"]}), ("conflict", {"conflict"}))
        self.cli("withdraw", "--story", "three", "--by", "Mina")
        self.assertEqual(self.rule()["state"], "confirmed")

    def test_two_references_alone_stay_provisional(self):
        self.stories()
        self.run_teach("Omid", "--reference", "a table")
        self.assertEqual(self.run_teach("Sara", "--reference", "another table")["state"], "provisional")
        self.assertEqual(self.rule()["state"], "provisional")
        self.assertEqual(self.run_teach("Reza", "--story", "one")["state"], "confirmed")
        self.assertEqual(self.rule()["origins"], [origin("Omid", reference="a table"),
                                                  origin("Sara", reference="another table"), origin("Reza", "one")])
        self.cli("withdraw", "--story", "one", "--by", "Mina")
        self.assertEqual(self.rule()["state"], "provisional")

    # Points to watch ---------------------------------------------------------------------
    def test_the_confirmation_is_no_second_rule(self):
        self.asked()
        for by, name in (("Omid", "one"), ("Sara", "two")):
            self.add(name)
            self.teach(by, story=name)
        with World(self.world) as w:
            lessons = [r["payload"] for r in w.project(v3.OWNER, v3.GRAPH_SCOPE)["records"] if r["kind"] == "lesson"]
            self.assertEqual(list(rules(w, v3.OWNER, v3.GRAPH_SCOPE)[tuple(PAIR)]), ["niece"])
        self.assertEqual(sorted("compose" in p for p in lessons), [False, True])

    def test_many_teachings_stay_within_the_limit_of_support_sets(self):
        self.asked()
        many = 14                                                          # 91 pairs, and 64 are allowed
        for i in range(many):
            self.add(f"s{i}")
            self.assertEqual(self.teach(f"P{i}", story=f"s{i}")["state"], "confirmed" if i else "provisional")
        self.assertEqual(len(self.answer()["rules"][0]["origins"]), many)
        for i in range(many):                                              # the last two pair up only now
            self.direct("withdraw", story=f"s{i}", by="Mina")
            left = many - 1 - i
            self.assertEqual(self.state(), "confirmed" if left > 1 else "provisional" if left else "missing")

    def test_more_teachings_than_support_sets(self):
        self.asked()
        self.add("one")
        with mock.patch("adapters.readers.teachings.MAX_SETS", 2):
            for i in range(4):
                self.teach(f"P{i}", story="one")
            self.assertEqual(len(self.answer()["rules"][0]["origins"]), 2)
        self.assertEqual(self.state(), "provisional")

    def test_an_interrupted_withdrawal_of_a_rule_is_finished_by_the_same_command(self):
        def prepare():
            self.setUp()
            self.asked()
            for by, name, rule in (("Omid", "one", NIECE), ("Sara", "two", NIECE), ("Reza", "three", COUSIN)):
                self.add(name)
                self.teach(by, rule, story=name)
        stopped = 0
        while True:
            prepare()
            commits = 0

            def stop(world):
                nonlocal commits
                commits += 1
                if commits > stopped:
                    raise KeyboardInterrupt
            plain = World._bump
            with mock.patch.object(World, "_bump", lambda w: (stop(w), plain(w))[1]):
                try:
                    out = self.direct("withdraw", rule=PAIR, by="Mina")
                except KeyboardInterrupt:
                    out = None
            if out is None:
                left = self.answer()["status"]
                again = self.direct("withdraw", rule=PAIR, by="Mina")
                self.assertTrue(again["ok"] or left == "missing", (stopped, left, again))
            with self.subTest(stopped=stopped):
                self.assertEqual(self.state(), "missing")
                self.add("four")
                self.assertEqual(self.teach("Nima", story="four")["state"], "provisional")   # nothing old helps
            if out is not None:
                break
            stopped += 1
        self.assertGreater(stopped, 5)
        self.assertEqual(sorted(out["target"]["rules_stopped"]), [COUSIN, NIECE])

    def test_an_interrupted_teaching_is_finished_by_the_same_command(self):
        self.interrupted(lambda: self.teach("Omid", story="one"))

    def test_an_interrupted_teaching_beside_a_rule_from_before_is_finished_too(self):
        self.interrupted(lambda: self.before("Omid", story="one"))

    def interrupted(self, first):
        """Stop the second teaching at each of its writes in turn."""
        stopped, done = 0, False
        plain = World._bump
        while not done:
            self.setUp()
            self.asked()
            for name in ("one", "two"):
                self.add(name)
            first()
            seen = 0

            def bump(world):
                nonlocal seen
                seen += 1
                if seen > stopped:
                    raise KeyboardInterrupt
                return plain(world)
            with self.subTest(stopped=stopped):
                with mock.patch.object(World, "_bump", bump):
                    try:
                        self.teach("Sara", story="two")
                        done = True
                    except KeyboardInterrupt:
                        pass
                if not done:
                    self.assertIn(self.state(), ("provisional", "confirmed"))                # never lost
                    self.teach("Sara", story="two")
                self.assertEqual(self.state(), "confirmed")
            stopped += 1
        self.assertGreater(stopped, 2)

    def test_a_dependent_teaching_of_another_result_is_refused(self):
        self.asked()
        for name in ("one", "two"):
            self.add(name)
        self.teach("Omid", story="one")
        for by, name in (("Omid", "two"), ("Sara", "one")):
            out = self.teach(by, COUSIN, ok=False, story=name)
            self.assertEqual((out["reason"], out["stored"]["rule"]), ("another_rule_is_stored", NIECE))
        self.assertEqual(self.state(), "provisional")

    def test_a_conflict_is_shown_when_only_one_of_the_results_leads_to_an_answer(self):
        self.add("long", edges=[*ASKED, ("Mona", "son", "Nils")])
        for edge in (*ASKED, ("Mona", "son", "Nils")):
            self.direct("confirm", relation=list(edge), by="Mina")
        for name in ("one", "two"):
            self.add(name)
        self.teach("Omid", ["niece", "son", "grandnephew"], reference="a table")
        self.teach("Omid", story="one")
        self.teach("Sara", COUSIN, story="two")
        out = self.direct("ask", question=["Kim", "Nils"])
        self.assertEqual((out["status"], out["relation"]), ("conflict", None))

    # Journals from before this change ------------------------------------------------------
    def before(self, by, rule=NIECE, bound=True, **where):
        """Teach as the earlier command did: one record per person and pair, and one rule."""
        with World(self.world) as w:
            bind_origins(w, v3.OWNER, v3.GRAPH_SCOPE, v3.TAUGHT)
            label = {"schema": v3.TAUGHT, "rule": rule, "taught_by": by, "story": None, "reference": None,
                     "note": None, **where}
            learn_rule(w, v3.OWNER, v3.GRAPH_SCOPE, tuple(rule[:2]), rule[2], label, by)
            if bound:
                bind_origins(w, v3.OWNER, v3.GRAPH_SCOPE, v3.TAUGHT)

    def test_a_rule_from_before_is_provisional_and_can_be_confirmed(self):
        for bound in (True, False):
            with self.subTest(bound=bound):
                self.setUp()
                self.asked()
                for name in ("one", "two"):
                    self.add(name)
                self.before("Omid", bound=bound, story="one")
                rule = self.answer()["rules"][0]
                self.assertEqual((rule["state"], rule["origins"]), ("provisional", [origin("Omid", "one")]))
                self.assertEqual(self.teach("Sara", story="two")["state"], "confirmed")
                self.assertEqual(self.answer()["rules"][0]["origins"], [origin("Omid", "one"), origin("Sara", "two")])
                self.withdraw_check("Omid")
                self.assertEqual(self.state(), "provisional")
                self.withdraw_check("Sara")
                self.assertEqual(self.state(), "missing")

    def test_a_rule_from_before_falls_with_its_only_check(self):
        for where in ({"story": "one"}, {"reference": "a table"}):
            with self.subTest(where=where):
                self.setUp()
                self.asked()
                self.add("one")
                self.before("Omid", **where)
                self.assertEqual(self.state(), "provisional")
                self.withdraw_check("Omid")
                self.assertEqual(self.state(), "missing")

    def test_a_teaching_left_by_an_earlier_withdrawal_confirms_nothing(self):
        self.asked()
        for name in ("one", "two"):
            self.add(name)
        self.before("Omid", story="one")
        with World(self.world) as w:                 # the earlier command withdrew the rule and left the check
            w.withdraw(v3.OWNER, "rules", f"rules/{v3.GRAPH_SCOPE}/brother/daughter", 1)
        self.assertEqual(self.teach("Sara", story="two")["state"], "provisional")

    def test_a_rule_without_a_label_stays_provisional(self):
        self.asked()
        self.add("one")
        with World(self.world) as w:
            learn_rule(w, v3.OWNER, v3.GRAPH_SCOPE, tuple(PAIR), "niece", {"case": "bench"}, "bench")
        rule = self.answer()["rules"][0]
        self.assertEqual((rule["state"], rule["origins"], rule["use"]), ("provisional", [], "unlabelled"))
        self.assertEqual(self.teach("Sara", COUSIN, ok=False, story="one")["reason"], "another_rule_is_stored")
        self.assertEqual(self.teach("Sara", story="one")["state"], "provisional")
        self.assertEqual(self.answer()["rules"][0]["origins"], [origin("Sara", "one")])
        self.direct("withdraw", story="one", by="Mina")
        self.assertEqual(self.state(), "provisional")                      # the unlabelled rule is untouched
        self.direct("withdraw", rule=PAIR, by="Mina")
        self.assertEqual(self.state(), "missing")


if __name__ == "__main__":
    unittest.main()
