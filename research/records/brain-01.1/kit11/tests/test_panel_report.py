import unittest
from panel_report import report

class Panel(unittest.TestCase):
    def setUp(self):
        self.ids = list("abcd")
        self.rows = [dict(case=i, gold="yes", C="yes", D="yes", E="yes",
                          links={k:["x"] for k in ("gold","C","D","E")},
                          D_cells=0,E_cells=0,E_eligible=0) for i in self.ids]

    def test_inconclusive_even_if_correct(self):
        self.assertEqual(report(self.ids,self.rows)["E_exposure_verdict"], "inconclusive_no_exposure")

    def test_correct_answer_cannot_clear_bad_link(self):
        self.rows[0].update(E_cells=1,E_eligible=1)
        self.rows[0]["links"]["E"].append("bad")
        data = report(self.ids,self.rows)
        self.assertEqual(data["arms"]["E"]["supported_correct"], 4)
        self.assertTrue(data["E_panel_quarantine"])

    def test_missing_case_and_unexplained_difference(self):
        with self.assertRaises(ValueError):
            report(self.ids,self.rows[:-1])
        self.rows[1]["E"] = "other"
        with self.assertRaises(ValueError):
            report(self.ids,self.rows)

    def test_unsupported_coverage_veto_reported_separately(self):
        self.rows[1].update(gold=None,C="wrong",D="wrong",E=None,E_cells=1,E_eligible=1)
        data = report(self.ids,self.rows)
        self.assertEqual(data["E_panel_veto_counts_vs_C"]["lost_coverage"], 1)
        self.assertEqual(data["E_panel_veto_counts_vs_C"]["new_wrong_accept"], 0)
        self.assertEqual(data["comparisons"]["E_vs_C"]["wrong_accepts_removed"], 1)
