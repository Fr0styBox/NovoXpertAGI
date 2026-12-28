"""Synthetic checks for the seven rules. These examples contain no ERGT outputs."""
from dataclasses import replace
import math
import unittest

from geometry_contract import Key, Site, shift
from guarded_geometry import Check, Evidence, FrozenRead, calibrate, freeze, guarded, shadow


class Tiny:
    requires_grad = False

    def __init__(self, shape, values=None):
        self.shape, self.values = shape, dict(values or {})

    def __getitem__(self, index):
        return self.values.get(index, True if len(self.shape) == 2 else .4)

    def __setitem__(self, index, value):
        self.values[index] = value

    def clone(self):
        return Tiny(self.shape, self.values)


K = Key("local-v1", "masked-role-offset", 0, "anchor_to_mention")
A = Evidence("obs-a", "r1", "a", 1, K, .8, "proof-1", True, True, False)
B = Evidence("obs-b", "r2", "b", 2, K, .9, "proof-2", True, True, False)
C = Evidence("obs-c", "r3", "c", 3, K, .7, "proof-3", True, True, False)
G, EMPTY = frozenset({"role-a"}), frozenset()
IDS = ("d", "e", "f")
OUT = ("g", "h", "i", "j")
CHECKS = (Check("d", True, G, EMPTY, G, "a", None, "a"),
          Check("e", True, G, G, G, "b", "b", "b"),
          Check("f", False, EMPTY, EMPTY, EMPTY, None, None, None))
SITE = Site(K, 0, 0, 1)


def snapshot(events=(A, B), **kwargs):
    opts = dict(revision="synthetic-v1", cutoff=5, donor_ids=("a", "b", "c"))
    opts.update(kwargs)
    return freeze(events, K, **opts)


def vote(view, checks=CHECKS, ids=IDS, out=OUT):
    return calibrate(view, checks, calibration_ids=ids, held_out_ids=out)


class Rules(unittest.TestCase):
    def setUp(self):
        self.v = snapshot()
        self.t = vote(self.v)

    def test_01_generated_descendants_never_verify_themselves(self):
        recycled = [replace(B, root="child"+str(i), event=str(i), prior_derived=True)
                    for i in range(100)]
        self.assertEqual(snapshot([A, *recycled]).status, "insufficient")
        self.assertEqual(snapshot([A, B, *recycled]), self.v)

    def test_02_immutable_replay_1000_and_deliberate_misuse(self):
        raw = Tiny((1, 1, 3, 3))
        read = FrozenRead(raw, Tiny((1, 3)), [SITE], scope=K.scope, active_worlds={0})
        out = [read.apply(self.v, self.t, mode="E")[0][SITE.cell()] for _ in range(1000)]
        self.assertEqual(max(out) - min(out), 0)
        self.assertGreater(out[0], .4)
        self.assertFalse(raw.values)
        # Positive control. Deliberate misuse of a scalar, outside the read interface.
        self.assertGreater(guarded(out[0], K, self.v, self.t).after, out[0])
        raw[SITE.cell()] = .6
        with self.assertRaises(ValueError):
            read.apply(self.v, self.t, mode="E")

    def test_03_independent_lineage(self):
        self.assertEqual(snapshot([A] * 10 + [replace(A, event="copy")]).status, "insufficient")
        for b in (replace(B, episode=A.episode), replace(B, receipt=A.receipt)):
            self.assertEqual(snapshot([A, b]).status, "dependent")
        self.assertEqual(snapshot([B, A]), self.v)
        self.assertEqual(snapshot([A, B, replace(A, event="copy")]), self.v)

    def test_04_conflict_and_sign_disagreement(self):
        self.assertEqual(shadow(.4, K, snapshot(conflict=True)).after, .4)
        for w in (.1, .4):
            self.assertEqual(shadow(.4, K, snapshot([A, replace(B, raw=w)])).reason,
                             "no_consensus")
        self.assertEqual(snapshot([A, B, replace(A, event="a2", raw=.6)]).status, "conflict")

    def test_05_correct_answer_alone_is_insufficient(self):
        for b in (replace(B, verified_binding=False), replace(B, independent=False),
                  replace(B, receipt=""), replace(B, commit=6), replace(B, episode="g")):
            self.assertEqual(snapshot([A, b]).status, "insufficient")

    def test_06_gate_and_shadow(self):
        self.assertEqual(guarded(.4, K, self.v).after, .4)
        self.assertEqual(guarded(.4, K, self.v, self.t), shadow(.4, K, self.v))
        same = tuple(replace(r, c_links=r.probe_links) for r in CHECKS)
        self.assertEqual(vote(self.v, same).status, "unproven")
        less = (CHECKS[0], replace(CHECKS[1], changed_cell=False), CHECKS[2])
        self.assertEqual(vote(self.v, less).status, "unproven")
        self.assertEqual(guarded(.4, K, self.v, self.t, suspended=True).after, .4)

    def test_06_correct_answer_with_a_false_link_is_harm(self):
        checks = (CHECKS[0], replace(CHECKS[1], probe_links=G | {"false"}), CHECKS[2])
        self.assertEqual(vote(self.v, checks).status, "quarantined")

    def test_06_abstention_to_wrong_is_harm(self):
        checks = (*CHECKS[:2], replace(CHECKS[2], changed_cell=True, probe="bad"))
        t = vote(self.v, checks)
        self.assertEqual((t.harmed, t.repaired, t.u), (1, 1, 0))
        self.assertEqual(guarded(.4, K, self.v, t).after, .4)

    def test_06_coverage_loss_and_wrong_to_wrong(self):
        for c, p in (("b", None), ("x", "y"), ("b", "x")):
            rows = (CHECKS[0], replace(CHECKS[1], c=c, probe=p), CHECKS[2])
            self.assertEqual(vote(self.v, rows).status, "quarantined")

    def test_06_no_tuning_on_scored_rows(self):
        with self.assertRaises(ValueError):
            vote(self.v, out=("d","h","i","j"))
        with self.assertRaises(ValueError):
            vote(self.v, out=("a","h","i","j"))
        with self.assertRaises(ValueError):
            vote(self.v, CHECKS[1:])
        with self.assertRaises(ValueError):
            vote(self.v, checks=(replace(CHECKS[0], changed_cell=False), *CHECKS[1:]))

    def test_06_dropped_donor_stays_out_of_test(self):
        with self.assertRaises(ValueError):
            vote(self.v, out=("c", "h", "i", "j"))

    def test_06_safe_abstention_is_a_coverage_veto_not_an_error(self):
        checks = (CHECKS[0], replace(CHECKS[1], c="wrong", probe=None), CHECKS[2])
        t = vote(self.v, checks)
        self.assertEqual((t.harmed, t.coverage_losses, t.u), (0, 1, 0))

    def test_07_revocation_and_local_rebuild(self):
        before = snapshot([A, B, C])
        prior = vote(before)
        after = snapshot([A, B, C], revoked={"r1"})
        self.assertEqual(after, snapshot([C, B, A, A], revoked={"r1"}))
        self.assertEqual(after.entries, snapshot([C, B], revoked={"r1"}).entries)
        self.assertEqual(len(after.entries), 2)
        self.assertEqual(guarded(.4, K, after, prior).after, .4)
        self.assertGreater(guarded(.4, K, after, vote(after)).after, .4)
        self.assertEqual(snapshot([A,B,C], revoked={"r1","r2"}).status, "insufficient")

    def test_checkpoint_or_policy_change(self):
        new = snapshot(revision="new-checkpoint")
        self.assertEqual(guarded(.4, K, new, self.t).after, .4)

    def test_direction_scope_world_and_context(self):
        for k in (replace(K, scope="project-b"), replace(K, direction="mention_to_anchor"),
                  replace(K, world=1), replace(K, pattern="other")):
            self.assertEqual(guarded(.4, k, self.v, self.t).after, .4)

    def test_exact_dose_and_parent_control(self):
        st = guarded(.4, K, self.v, self.t)
        self.assertEqual((st.r, st.q, st.u), (1., .5, 1.))
        d = math.log(6)  # odds ratio 6 for 0.8 compared with 0.4
        d = (d + math.log(13.5)) / 2
        self.assertAlmostEqual(st.delta, .1 * math.tanh(d))
        self.assertAlmostEqual(st.after, 1 / (1 + 1.5 * math.exp(-st.delta)))
        self.assertAlmostEqual(shift(.4, [("r1",.8),("r2",.9)]), .448813669530456)

    def test_bound_direction_and_extremes(self):
        for w in [0, 1, .2, .5, .75, .8, .99, 1e-8, 1-1e-8]:
            st = guarded(w, K, self.v, self.t)
            self.assertLessEqual(abs(st.after-w), math.tanh(.025)+1e-14)
            if w > .9 and w < 1:
                self.assertLess(st.after, w)
            if w == 0 or w == 1:
                self.assertEqual(st.after, w)

    def test_tensor_direction_mask_and_default_off(self):
        base = Tiny((1, 2, 4, 4))
        mask = Tiny((1, 4), {(0, 3): False})
        sites = [SITE, Site(K, 0, 0, 3), Site(K, 0, 2, 2),
                 Site(replace(K, world=1), 0, 0, 1)]
        read = FrozenRead(base, mask, sites, scope=K.scope, active_worlds={0})
        self.assertIs(read.apply(self.v, self.t)[0], base)
        self.assertIs(read.apply(self.v, mode="E")[0], base)
        self.assertEqual(set(read.apply(self.v, self.t, mode="E")[0].values), {SITE.cell()})
        self.assertEqual(read.apply(self.v, mode="probe")[0].values,
                         read.apply(self.v, self.t, mode="E")[0].values)

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            snapshot([A, replace(A, raw=.2)])
        with self.assertRaises(ValueError):
            snapshot([A, replace(B, raw=float("nan"))])
        with self.assertRaises(ValueError):
            FrozenRead(Tiny((1,1,3,3)), Tiny((1,3)), [SITE,SITE], scope=K.scope, active_worlds={0})
        with self.assertRaises(ValueError):
            guarded(float("nan"), K, self.v, self.t)
