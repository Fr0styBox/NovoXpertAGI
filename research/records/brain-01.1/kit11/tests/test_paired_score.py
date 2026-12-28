"""Synthetic metric checks. No ERGT model is used."""

from itertools import product
import json
import unittest

from paired_score import score


def case(i, gold, c, d, e):
    return dict(case=f"private-{i}", gold=gold, C=c, D=d, E=e)


class TestPairedScore(unittest.TestCase):
    def test_transitions_include_harm_even_with_a_net_gain(self):
        data = [
            case(0, "x", None, "x", "x"),
            case(1, "x", "x", "x", "y"),
            case(2, "x", "y", "y", "x"),
            case(3, "x", None, "y", "y"),
            case(4, None, None, None, "z"),
            case(5, None, "y", None, None),
            case(6, "x", "y", "y", "z"),
        ]
        result = score(data)
        self.assertEqual((result["total"], result["supported"], result["unsupported"]), (7, 5, 2))
        e = result["arms"]["E"]
        self.assertEqual(e["supported_accuracy_pct"], 40)
        self.assertEqual(e["supported_wrong"], 3)
        self.assertEqual(e["unsupported_abstained"], 1)
        self.assertEqual(e["wrong_accepts"], 4)
        self.assertAlmostEqual(e["coverage_pct"], 600 / 7)
        p = result["comparisons"]["E_vs_C"]
        self.assertEqual((p["gains"], p["losses"]), (2, 1))
        self.assertEqual((p["new_wrong_accepts"], p["new_wrong_after_abstention"]), (3, 2))
        self.assertEqual((p["changed_wrong_to_wrong"], p["wrong_accepts_removed"]), (1, 2))
        self.assertEqual(p["transitions"]["unsupported_abstained->unsupported_accepted"], 1)
        self.assertEqual(p["delta_pp"]["supported_accuracy"], 20)
        self.assertEqual(p["delta_pp"]["unsupported_false_acceptance"], 0)
        self.assertNotIn("private-", json.dumps(result))

    def test_zero_denominators(self):
        res = score([case(0, None, None, None, "x")])
        self.assertIsNone(res["arms"]["C"]["accepted_accuracy_pct"])
        self.assertIsNone(res["arms"]["E"]["supported_accuracy_pct"])
        self.assertIsNone(res["comparisons"]["E_vs_C"]["delta_pp"]["accepted_accuracy"])
        self.assertEqual(res["arms"]["C"]["decision_accuracy_pct"], 100)
        res = score([case(0, "x", "x", None, None)])
        self.assertIsNone(res["arms"]["C"]["unsupported_false_acceptance_pct"])
        self.assertEqual(res["comparisons"]["E_vs_C"]["losses"], 1)
        self.assertEqual(res["comparisons"]["E_vs_C"]["new_wrong_accepts"], 0)

    def test_all_answer_combinations(self):
        values = (None, "x", "y", "z")
        rows = [case(i, *t) for i, t in enumerate(product(values, repeat=4))]
        result = score(rows)
        for name, p in result["comparisons"].items():
            a, b = (result["arms"][k] for k in name.split("_vs_"))
            self.assertEqual(sum(p["transitions"].values()), len(rows))
            self.assertEqual(p["gains"] - p["losses"], a["supported_correct"] - b["supported_correct"])
            self.assertEqual(p["new_wrong_accepts"] - p["wrong_accepts_removed"],
                             a["wrong_accepts"] - b["wrong_accepts"])

    def test_fail_closed_on_invalid_panels(self):
        one = case(0, "x", "x", None, "x")
        for bad in ([], None, [one, one], [dict(one, case=None)], [dict(one, gold="")],
                    [dict(one, D=1)], [dict(one, E=" x")], [dict(one, extra=True)],
                    [{k: v for k, v in one.items() if k != "E"}]):
            with self.assertRaises(ValueError):
                score(bad)
