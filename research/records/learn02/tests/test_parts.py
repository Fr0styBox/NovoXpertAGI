"""Tests without a reader, without torch and without the shared lock.   python -B tests/test_parts.py"""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.dont_write_bytecode = True
import common, eliminate, learn, score

# d's story: daughter, uncle. Two rules explain it, one of them in both donors.
A, B, C = ("daughter", "uncle", "brother"), ("sister", "aunt", "brother"), ("niece", "uncle", "sister")


class Parts(unittest.TestCase):
    def test_hypotheses_of_a_failed_derivation(self):
        edges = [("a", "daughter", "b", "1"), ("b", "uncle", "c", "2")]
        got = eliminate.hypotheses(edges, {}, ["brother", "sister"], ("a", "c"))
        self.assertEqual(got, {"brother": {("daughter", "uncle", "brother")}, "sister": {("daughter", "uncle", "sister")}})
        self.assertIsNone(eliminate.hypotheses(edges, {("daughter", "uncle"): {"brother": "r"}}, ["brother"], ("a", "c")))
        self.assertEqual(eliminate.hypotheses(edges[:1], {}, ["brother"], ("a", "c")), {})       # a missing relation, no rule helps

    def test_one_and_two_donors(self):
        one = ("d1", {"brother": {A}}, "brother")
        self.assertEqual(eliminate.seek([one], 1)["lesson"], list(A))
        self.assertIsNone(eliminate.seek([one], 2)["lesson"])
        both = eliminate.seek([("d1", {"brother": {A, B}}, "brother"), ("d2", {"brother": {A}}, "brother")], 2)
        self.assertEqual((both["lesson"], both["answers"], both["support"]), (list(A), 2, ["d1", "d2"]))
        self.assertIsNone(eliminate.seek([("d1", {"brother": {A, B}}, "brother")] * 2, 2)["lesson"])    # two survive

    def test_a_contradicted_rule_is_never_admitted(self):
        donors = [("d1", {"brother": {A}}, "brother"), ("d2", {"brother": {A}, "uncle": {C}}, "uncle"), ("d3", {"brother": {A}}, "brother")]
        self.assertNotEqual(eliminate.seek(donors, 2)["lesson"], list(A))

    def test_an_unexplained_donor(self):
        donors = [("d1", {"brother": {A}}, "brother"), ("bad", {"aunt": {C}}, "son"), ("d2", {"brother": {A}}, "brother")]
        self.assertEqual(eliminate.seek(donors, 2)["lesson"], list(A))
        self.assertEqual(eliminate.seek(donors, 2, "strict")["end"], "emptied")
        many = [donors[0]] + [donors[1]] * 5 + [donors[2]]                                       # 2 of 7 is under a third
        self.assertIsNone(eliminate.seek(many, 2)["lesson"])

    def test_budget(self):
        got = eliminate.seek([("d", {"aunt": {C}}, "son")] * 40, 1)
        self.assertEqual((got["answers"], got["end"]), (12, "budget"))

    def test_checker_knows_donors_only(self):
        with self.assertRaises(KeyError):
            learn.Checker({"d": dict(answer="son", family={})}).story("scored")

    def test_changes(self):
        no, son, aunt, clash = ["missing", None], ["answered", "son"], ["answered", "aunt"], ["conflict", None]
        for before, after, target, want in ((no, son, "son", "gained"), (no, aunt, "son", "new wrong"), (no, son, None, "new wrong"),
                                             (son, clash, "son", "lost"), (son, aunt, "son", "lost and wrong"), (no, clash, "son", "")):
            self.assertEqual(learn.change(before, after, target), want)

    def test_the_harm_count_catches_a_planted_wrong_rule(self):
        """A trap has no right answer. The planted rule answers it, and the verdict cannot be "supported"."""
        gold = {f"n{i}": dict(target="son", need=["x+y"]) for i in range(20)} | {f"t{i}": dict(target=None, need=[], trap_for=["x+y", []]) for i in range(6)}
        before = dict.fromkeys(gold, ["missing", None])
        cell = dict(before=before, lessons={"p+q+r": dict(after={k: ["answered", "son"] for k in gold})})
        row = score.tally(cell, ["p", "q", "r"], gold, "x+y", list(gold))
        self.assertEqual((row["gained"], row["wrong on traps"]), (20, 6))
        self.assertEqual(score.verdict({"x+y": row})["verdict"], "partial")

    def test_the_bank_catches_a_wrong_rule(self):
        bank = learn.Bank(dict(pairs={"son+brother": {"son": 9, "no word": 1}},
                               chains=[[[["0", "son", "1"], ["1", "brother", "2"], ["1", "father", "0"], ["2", "brother", "1"]], "son"]]))
        self.assertEqual(bank.score({}, ("x", "y"), ["son", "brother", "son"])["changes"], {"gained": 1})
        wrong = bank.score({}, ("x", "y"), ["son", "brother", "nephew"])
        self.assertEqual((wrong["changes"], wrong["tree_agrees"]), ({"new wrong": 1}, 0.0))

    def test_permutation_of_checkpoints(self):
        self.assertAlmostEqual(score.permutation([5, 6, 7, 8], [1, 2, 3, 4]), 2 / 70)
        self.assertGreater(score.permutation([5, 6, 7, 3], [1, 2, 4, 4]), 0.05)

    def test_verdict_lines(self):
        row = lambda g, lost=0, wrong=0: {"n": 20, "gained": g, "lost": lost, "new wrong": wrong, "all": 100}
        v = lambda *rows: score.verdict({str(i): r for i, r in enumerate(rows)})["verdict"]
        self.assertEqual(v(row(18), row(18), row(18), row(8)), "supported")
        self.assertEqual(v(row(20), row(20), row(10), row(10)), "partial")
        self.assertEqual(v(row(18), row(18), row(18), row(18, wrong=21)), "partial")
        self.assertEqual(v(row(20), row(0), row(0), row(0)), "not supported")

    def test_empty_panels_do_not_divide_by_zero(self):
        nothing = {"n": 0, "gained": 0, "lost": 0, "new wrong": 0, "all": 0}
        self.assertIn("not applicable", score.verdict({"a": nothing, "b": nothing})["verdict"])
        self.assertIn("not applicable", score.verdict({})["verdict"])
        self.assertEqual(score.verdict({"a": nothing, "b": dict(nothing, n=5, gained=5, all=5)})["rules_at_or_above"], 1)
        empty = {t: {"a+b": {}} for t in common.TAGS}
        self.assertIn("not applicable", score.compare(empty, *score.FIRST, ["a+b"])["verdict"])
        cell = dict(before={}, lessons={}, orders={"two": {}})
        self.assertEqual(score.expected_gain(cell, {}, "a+b", []), {})
        self.assertEqual(score.tally(cell, None, {}, "a+b", [])["n"], 0)

    def test_a_reader_difference_over_checkpoints(self):
        gain = {t: {"a+b": {"s1": 0.9 if t.startswith("ergt_identity-") else 0.2, "s2": 1.0}} for t in common.TAGS}
        got = score.compare(gain, *score.FIRST, ["a+b"])
        self.assertEqual((got["verdict"], got["difference"], got["p"]), ("better", 0.35, 0.0286))


if __name__ == "__main__":
    unittest.main()
