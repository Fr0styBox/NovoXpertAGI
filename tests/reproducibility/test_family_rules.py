# SPDX-License-Identifier: MIT
"""The package family-rules-1 against new invented families, and the form of its file.

A smaller run than ``build.py --check``, with other seeds, so it is a second look and not a copy.
"""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/benchmarks/family-rules-1"))
from families import TYPE, WORDS, always, count  # noqa: E402

PACKAGE = json.loads((ROOT / "applications/cli/data/family-rules-1.json").read_text(encoding="ascii"))
GROUPS = {g: {tuple(r["rule"]) for r in PACKAGE["rules"] if r["group"] == g} for g in PACKAGE["groups"]}


class FamilyRules(unittest.TestCase):
    def test_new_families_put_every_rule_into_the_same_group(self):
        both, blended = (always(count(kind, True, 250, "test")) for kind in ("both_sides", "blended"))
        self.assertEqual(both & blended, GROUPS["always"])
        self.assertEqual(both - blended, GROUPS["usual"])
        self.assertFalse(GROUPS["never"] & (both | blended))

    def test_the_rules_of_issue_43_only_look_true(self):
        for first, second, result in (("nephew or niece", "aunt or uncle", "sibling"), ("grandchild", "aunt or uncle", "child"),
                                      ("nephew or niece", "grandparent", "parent"), ("grandchild", "grandparent", "spouse")):
            found = {r for r in GROUPS["never"] if tuple(TYPE[w] for w in r) == (first, second, result)}
            self.assertEqual(len(found), 4, (first, second))

    def test_the_file_says_for_every_rule_where_it_ends(self):
        pairs, words = [r["rule"][:2] for r in PACKAGE["rules"]], {w for pair in WORDS.values() for w in pair}
        self.assertEqual(len(pairs), len({tuple(p) for p in pairs}))
        self.assertEqual({g: len(r) for g, r in GROUPS.items()}, {"always": 38, "usual": 62, "never": 24})
        for r in PACKAGE["rules"]:
            with self.subTest(rule=r["rule"]):
                self.assertLessEqual(set(r["rule"]), words)
                self.assertTrue(r["limits"])
                true, total = map(sum, zip(*r["checked"].values()))
                self.assertGreater(total, 1000)
                self.assertEqual(true == total, r["group"] == "always")
                self.assertEqual(r["counterexample"] is None, r["group"] == "always")
                if r["counterexample"]:
                    (a, first, b), (b2, second, c) = r["counterexample"]["relations"]
                    self.assertEqual(([first, second], b), (r["rule"][:2], b2))
                    self.assertEqual(len({a, b, c}), 3)


if __name__ == "__main__":
    unittest.main()
