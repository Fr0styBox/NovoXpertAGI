"""Contract tests with synthetic inputs. Run with python -B test_contract.py."""
import itertools
import unittest
from dataclasses import replace

from geometry_contract import Key, Observation, Site, apply_final, log_odds, materialize, shift


class Array:
    """Small interface double, independent of Torch."""
    requires_grad = False

    def __init__(self, shape, value):
        self.shape = shape
        self.data = {i:value for i in itertools.product(*(range(n) for n in shape))}

    def __getitem__(self, p):
        return self.data[p]

    def __setitem__(self, p, v):
        self.data[p] = v

    def clone(self):
        other = Array(self.shape, 0)
        other.data = self.data.copy()
        return other


class TestContract(unittest.TestCase):
    def setUp(self):
        self.key = Key("p:v1","local-pattern",1,"anchor_to_mention")
        self.site = Site(self.key, 0, 1, 2)
        self.a = Observation("e1","r1","past1",self.key,0.8,True)
        self.b = Observation("e2","r2","past2",self.key,0.9,True)
        self.c = Observation("e3","r3","past3",self.key,0.7,True)
        self.weights = Array((1,2,4,4), 0.4)
        self.valid = Array((1,4),True)
        self.valid[0,3] = False

    def view(self, history=None, removed=()):
        return materialize(history if history is not None else [self.a,self.b],removed,"now","p:v1")

    def apply(self, sites=None, history=None):
        return apply_final(self.weights,self.valid,sites or [self.site],self.view(history),"p:v1",True)

    def test_disabled_same_object(self):
        out,trace = apply_final(self.weights,self.valid,[self.site],self.view(),"p:v1")
        self.assertIs(out,self.weights)
        self.assertFalse(trace)

    def test_edited_cell_only(self):
        out,trace = self.apply()
        self.assertEqual(len(trace),1)
        self.assertEqual({i for i in out.data if out[i]!=self.weights[i]},{(0,1,1,2)})
        self.assertEqual(self.weights[0,1,1,2],0.4)
        self.assertAlmostEqual(log_odds(out[0,1,1,2])-log_odds(0.4),0.2)

    def test_reverse_is_distinct(self):
        key = replace(self.key,direction="mention_to_anchor")
        site = replace(self.site,key=key)
        self.assertEqual(self.apply([site])[1],[])
        _,log = self.apply([site],[replace(self.a,key=key),replace(self.b,key=key)])
        self.assertEqual(log[0][0],(0,1,2,1))

    def test_same_provenance_never_counts_twice(self):
        self.assertFalse(self.view([self.a,self.a,replace(self.a,event="copy")]))
        self.assertFalse(self.view([self.a,self.b,replace(self.a,event="dup",weight=0.3)]))

    def test_current_unchecked_and_derived_ineligible(self):
        for o in [replace(self.a,episode="now"),replace(self.a,verified=False),
                  replace(self.a,derived_from_prior=True)]:
            self.assertFalse(self.view([o,self.b]))

    def test_scope_isolated(self):
        self.assertFalse(materialize([self.a,self.b],[],"now","p:v2"))
        out,log = apply_final(self.weights,self.valid,[self.site],self.view(),"p:v2",True)
        self.assertIs(out,self.weights)
        self.assertEqual(log,[])

    def test_tombstone_and_alternate_support(self):
        self.assertFalse(self.view([self.a,self.b,self.a],["r1"]))
        self.assertEqual(self.view([self.a,self.b,self.c],["r1"]),self.view([self.b,self.c]))

    def test_replay_stability(self):
        self.assertEqual(self.view([self.b,self.a,self.b]),self.view())

    def test_opposed_updates_defer(self):
        self.assertFalse(self.apply(history=[self.a,replace(self.b,weight=0.1)])[1])

    def test_boundary_and_masks(self):
        for w in (0.,1.):
            self.weights[0,1,1,2] = w
            self.assertIs(self.apply()[0],self.weights)
        self.weights[0,1,1,2] = 0.4
        for pos in (1,3):
            self.assertIs(self.apply([replace(self.site, mention=pos)])[0],self.weights)

    def test_bad_input_rejected(self):
        with self.assertRaises(ValueError):
            self.view([self.a,replace(self.a,weight=0.1)])
        with self.assertRaises(ValueError):
            self.apply([self.site,self.site])
        with self.assertRaises(ValueError):
            self.apply([replace(self.site,mention=-1)])
        with self.assertRaises(ValueError):
            shift(float("nan"),self.view()[self.key])

    def test_bound_both_directions(self):
        for w in (0.0001,0.02,0.3,0.5,0.97,0.9999):
            for v in (0.03,0.98):
                y = shift(w,[("a",v),("b",v)])
                self.assertTrue(min(w,v)-1e-15 <= y <= max(w,v)+1e-15)
                self.assertLessEqual(abs(log_odds(y)-log_odds(w)),0.20000001)


if __name__ == "__main__":
    unittest.main(verbosity=2)
