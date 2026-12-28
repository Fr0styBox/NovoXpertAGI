"""Synthetic, dependency-free reference tests. No ERGT or product execution."""
import unittest
from induce import Observation, infer

S = frozenset
KEY = S([0])
INITIAL = (
    Observation(S(), False, False),
    Observation(S([0]), True, True),
    Observation(S([1, 2]), False, True),
)


def resolve(required, key=KEY, start=INITIAL):
    # Synthetic responder is kept outside the induction function.
    obs = list(start)
    trace = []
    for _ in range(4):
        result = infer(3, key, obs)
        if result.question is None:
            return result, trace, obs
        q = result.question
        trace.append(sorted(q))
        obs.append(Observation(q, bool(q & key), bool(q & required)))
    raise AssertionError("Question budget exhausted")


class Tests(unittest.TestCase):
    def test_failure_still_ambiguous(self):
        r = infer(3, KEY, INITIAL)
        self.assertEqual(r.status, "ambiguous")
        self.assertEqual(len(r.survivors), 3)
        self.assertIsNone(r.intended_key)
        self.assertEqual(r.question, S([1]))

    def test_identical_failure_different_answers(self):
        a, b = [resolve(S([0, i])) for i in (1, 2)]
        self.assertEqual(a[0].missing, (1,))
        self.assertEqual(b[0].missing, (2,))
        self.assertEqual(a[1], [[1], [2]])
        self.assertEqual(b[1], [[1]])

    def test_both_roles_needed(self):
        r, _, _ = resolve(S([0, 1, 2]))
        self.assertEqual(r.missing, (1, 2))

    def test_withdraw_last_answer(self):
        for k in (S([0, 1]), S([0, 2])):
            r, _, obs = resolve(k)
            self.assertEqual(r.status, "candidate")
            self.assertEqual(infer(3, KEY, obs[:-1]).status, "ambiguous")
            self.assertEqual(infer(3, KEY, obs), r)

    def test_withhold_failure(self):
        self.assertEqual(infer(3, KEY, INITIAL[:2]).status, "no_verified_failure")

    def test_no_authorized_question(self):
        r = infer(3, KEY, INITIAL, [S([1,2])])
        self.assertEqual(r.status, "ambiguous")
        self.assertIsNone(r.question)

    def test_conflict(self):
        obs = INITIAL + (Observation(S([1,2]), False, False),)
        self.assertEqual(infer(3, KEY, obs).status, "inconsistent_or_out_of_family")

    def test_reader_mismatch(self):
        self.assertEqual(infer(3, S([2]), INITIAL).status, "reader_execution_conflict")

    def test_role_permutation(self):
        perm = {0: 2, 1: 0, 2: 1}
        _, _, obs = resolve(S([0, 1]))
        shifted = [Observation(S(perm[i] for i in o.changed), o.executed_both,
                               o.required_both) for o in obs]
        self.assertEqual(infer(3, S([2]), shifted).missing, (0,))

    def test_invalid_input(self):
        for args in ((7,KEY,INITIAL), (3,S([True]),INITIAL), (3,S([3]),INITIAL),
                     (3,KEY,[Observation(S(),False,None)])):
            with self.assertRaises(ValueError):
                infer(*args)

    def test_exhaustive_three_role_keys(self):
        # Full observations for each of 49 ordered key pairs.
        groups = [S(i for i in range(3) if mask & (1 << i)) for mask in range(8)]
        for observed in groups[1:]:
            for intended in groups[1:]:
                rows = [Observation(q, bool(q & observed), bool(q & intended))
                        for q in groups]
                r = infer(3, observed, rows)
                if intended == observed:
                    self.assertEqual(r.status, "no_verified_failure")
                else:
                    self.assertEqual(r.status, "candidate")
                    self.assertEqual(r.intended_key, intended)
                    self.assertEqual(r.missing, tuple(sorted(intended - observed)))
                    self.assertEqual(r.extra, tuple(sorted(observed - intended)))


if __name__ == "__main__":
    unittest.main()
