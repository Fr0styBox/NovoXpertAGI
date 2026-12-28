"""One deliberately corrupted inverse-consistent pair on an invented graph."""
import unittest
from ask_policy import Claim
from trace_nt3 import groups,intervene,trace,probes,tier,plan_trace


class Planted(unittest.TestCase):
    def test_sole_fault_with_independent_probe(self):
        raw={(0,1,"p"),(1,0,"P"),(1,2,"q"),(2,1,"Q"),(3,4,"z"),(4,3,"Z")}
        bad={(0,2,"f"),(2,0,"F")}
        observed=raw|bad
        inv=lambda e:(e[1],e[0],e[2].swapcase())
        def compose(a,b):
            return "g" if (a,b)==("p","q") else None
        def solve(es):
            if (0,2,"f") in es: return dict(status="answered",answer="f",cost=1)
            if (0,1,"p") in es and (1,2,"q") in es:
                return dict(status="answered",answer="g",cost=2)
            return dict(status="no_path",answer=None,cost=None)
        tr=trace(observed,(0,2),compose,solve)
        rec=probes(observed,tr,inv,solve)
        self.assertEqual(len(rec),4)
        order=sorted(rec,key=lambda g:sorted(g))
        ids={g:str(i) for i,g in enumerate(order)}
        pool=[Claim(k,.3,False,False) for k in ids.values()]
        rank={ids[g]:tier(tr,g,r) for g,r in rec.items()}
        chosen=plan_trace(pool,rank,1)[0]
        proposed=order[int(chosen)]
        self.assertEqual(set(proposed),bad)
        self.assertEqual(intervene(observed,proposed,False),raw)
        self.assertEqual(solve(raw)["answer"],"g")
        self.assertEqual(solve(observed)["answer"],"f")
        self.assertEqual(len(groups(observed,inv)),4)
        self.assertEqual(trace(raw,(0,2),compose,solve).must,{(0,1,"p"),(1,2,"q")})
