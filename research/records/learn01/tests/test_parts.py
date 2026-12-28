"""Tests without a reader, without torch and without the shared lock.   python -B tests/test_parts.py"""
import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.dont_write_bytecode = True
import common, prepare, run, score

FAMILY = {"Al": {"Bea": "daughter", "Cy": "son", "Di": "daughter"}, "Bea": {"Al": "father", "Cy": "brother", "Di": "sister"},
          "Cy": {"Al": "father", "Bea": "sister", "Di": "sister"}, "Di": {"Al": "father", "Bea": "sister", "Cy": "brother"}}


class Parts(unittest.TestCase):
    def test_checker_sees_donors_only(self):
        ask = run.Checker({"donor": FAMILY})
        self.assertEqual(ask("donor", ("daughter", "sister"))["result"], "daughter")
        self.assertEqual(ask("donor", ("uncle", "aunt"))["status"], "no_case")
        with self.assertRaises(PermissionError):
            ask("scored-story", ("daughter", "sister"))

    def test_checker_does_not_pick_between_answers(self):
        family = {"A": {"B": "son", "C": "father", "D": "father-in-law"}, "B": {"C": "grandfather", "D": "grandfather"}, "C": {}, "D": {}}
        self.assertEqual(run.Checker({"d": family})("d", ("son", "grandfather"))["status"], "no_single_answer")
        family["A"]["D"] = None
        self.assertEqual(run.Checker({"d": family})("d", ("son", "grandfather"))["status"], "no_single_answer")

    def test_a_wrong_question_stays_wrong(self):
        slots = [({"id": "d"}, {"candidates": [["son", "sister"], ["daughter", "brother"]], "graph": ["daughter", "brother"]})]
        got = run.seek(lambda c: c["graph"], slots, run.Checker({"d": FAMILY}))
        self.assertEqual(got["lesson"], ["daughter", "brother", "son"])
        self.assertEqual(len(got["asked"]), 1)

    def test_budget_and_no_question(self):
        slots = [({"id": "d"}, {"candidates": [["x", "y"]], "graph": None})] * 9
        got = run.seek(lambda c: c["graph"], slots, run.Checker({"d": FAMILY}))
        self.assertEqual((got["lesson"], len(got["asked"])), (None, run.BUDGET))

    def test_outcomes(self):
        said = lambda r: {"status": "answered", "relation": r}
        self.assertEqual(score.outcome(said("son"), "son"), "correct")
        self.assertEqual(score.outcome(said("son"), "aunt"), "wrong")
        self.assertEqual(score.outcome(said("son"), None), "wrong")
        self.assertEqual(score.outcome({"status": "conflict", "relation": None}, "son"), "abstained")

    def test_counts(self):
        items = [dict(id=str(n), group="scored", wording="unseen", k=2) for n in range(3)] + [dict(id="d", group="donor", wording="seen", k=3)]
        gold = {str(n): dict(target="son", need=["a+b"] if n else []) for n in range(3)}
        no, yes, bad = dict(status="missing", relation=None), dict(status="answered", relation="son"), dict(status="answered", relation="aunt")
        t = score.compare({"0": yes, "1": no, "2": no}, {"0": bad, "1": yes, "2": bad}, items, gold, "a+b")
        self.assertEqual((t["needs_rule/unseen"]["gained"], t["needs_rule/unseen"]["new_wrong"], t["needs_rule/unseen"]["n"]), (1, 1, 2))
        self.assertEqual((t["no_need/unseen"]["lost"], t["no_need/unseen"]["new_wrong"]), (1, 1))

    def cells(self, gained, lost=0, learned=True):
        rows = {"needs_rule/unseen": dict(n=20, gained=gained, lost=0, new_wrong=0), "no_need/unseen": dict(n=60, gained=0, lost=lost, new_wrong=lost)}
        e = dict(panels=rows, restart_differs=[], command_line_differs=[], withdrawn_differs=[], donor_is_scored=False, plain_table_differs=[])
        nothing = {k: dict(v, gained=0) for k, v in rows.items()}
        return dict(episodes={"graph": e} if learned else {}, nothing_learned=nothing, choices=[], first_question_right=learned,
                    wrong_scope_differs=[], irrelevant_rule=nothing)

    def test_verdicts(self):
        v = lambda cells: score.verdict({str(i): c for i, c in enumerate(cells)})["transfer"]["verdict"]
        self.assertEqual(v([self.cells(18)] * 4), "supported")
        self.assertEqual(v([self.cells(18)] * 2 + [self.cells(18, learned=False)] * 2), "partial")
        self.assertEqual(v([self.cells(18)] + [self.cells(18, learned=False)] * 3), "not supported")
        self.assertEqual(v([self.cells(18, lost=5)] * 4), "partial")

    def test_sign_test(self):
        self.assertEqual(score.sign_test(0, 0), 1.0)
        self.assertAlmostEqual(score.sign_test(6, 0), 0.03125)

    def test_masking(self):
        self.assertEqual(prepare.masked("[Aa] saw [Bo]. [Bo] left!"), prepare.masked("[Cy] saw [Di]. [Ed] left!"))

    def test_lock_on_a_private_folder(self):
        with common.lock("nothing", needed=False):
            pass
        if str(common.LOCKDIR) not in sys.path:
            sys.path.append(str(common.LOCKDIR))
        import lock
        with tempfile.TemporaryDirectory() as folder:
            real, lock.L = lock.L, Path(folder) / "LOCK"
            try:
                with common.lock("test"):
                    self.assertEqual(len(list(lock.L.iterdir())), 1)
                    with self.assertRaises(SystemExit) as busy:
                        with common.lock("second"):
                            pass
                    self.assertEqual(busy.exception.code, 3)
                    self.assertTrue(lock.L.exists())       # the refusal did not remove the first lock
                self.assertFalse(lock.L.exists())
            finally:
                lock.L = real

    def test_an_unfrozen_or_changed_run_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / "data"
            common.save(data / "items.json", [1])
            common.save(data / "manifest.json", dict(stub=True, data={"items.json": common.sha(data / "items.json")}))
            self.assertTrue(common.check_frozen(folder)["stub"])
            common.save(data / "items.json", [2])
            with self.assertRaises(SystemExit):
                common.check_frozen(folder)
            common.save(data / "manifest.json", dict(stub=False, data={"items.json": common.sha(data / "items.json")}))
            with self.assertRaises(SystemExit):            # frozen for another manifest, or not frozen at all
                common.check_frozen(folder)


if __name__ == "__main__":
    unittest.main()
