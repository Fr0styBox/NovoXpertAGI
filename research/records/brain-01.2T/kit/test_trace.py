import math
import unittest
from ask_policy import Claim,plan
from trace_nt3 import trace, exact_group, groups, probes, intervene, tier, plan_trace
from trace_reader import capture


def reply(word, n):
    return dict(answer=word,cost=n,status="answered" if word else ("no_path" if n is None else "tie"))


def add(r,s):
    return {("u","v"):"p",("u","w"):"q",("p","z"):"s"}.get((r,s))


class TraceCases(unittest.TestCase):
    def test_diamond(self):
        edges=[(0,1,"u"),(1,3,"v"),(0,2,"u"),(2,3,"v"),(3,4,"z")]
        t=trace(edges,(0,4),add,lambda es:reply("s",3))
        self.assertEqual(t.must,{(3,4,"z")})
        self.assertEqual(t.may,set(edges))
        self.assertEqual(len(t.parents[0,3,"p"]),2)
        self.assertEqual(t.leaves(t.roots[0]),set(edges))

    def test_tie_and_gap(self):
        edges=[(0,1,"u"),(1,3,"v"),(0,2,"u"),(2,3,"w")]
        t=trace(edges,(0,3),add,lambda es:reply(None,2))
        self.assertEqual(len(t.roots),2)
        self.assertFalse(t.must)
        g=trace([(0,1,"z"),(1,3,"v")],(0,3),add,lambda es:reply(None,None))
        self.assertEqual(len(g.gap["blocked_joins"]),1)
        self.assertFalse(g.roots)

    def test_exact_inverse_only(self):
        e=(1,2,"r")
        def inv(x):
            a,b,r=x
            return b,a,{"r":"s","s":"r","x":"s"}[r]
        self.assertEqual(len(groups([e,(2,1,"s")],inv)),1)
        self.assertEqual(len(groups([e,(2,1,"x")],inv)),2)
        g=exact_group(e,inv)
        raw={e,(2,1,"x")}
        self.assertEqual(intervene(raw,g,False),{(2,1,"x")})
        self.assertEqual(intervene(raw,g,True),g)
        self.assertEqual(len(raw),2)

    def test_switch_competitor_and_bridge(self):
        e=(0,2,"z")
        raw=[e,(0,1,"u"),(1,2,"v")]
        def solve(es):
            return reply("z",1) if e in es else reply("p",2)
        t=trace(raw,(0,2),add,solve)
        self.assertEqual(len(t.contenders),2)
        ps=probes(raw,t,lambda e:None,solve)
        self.assertEqual([tier(t,g,p) for g,p in ps.items() if e in g],[2])
        t=trace([e],(0,2),add,lambda es:reply("z",1))
        g,p=next(iter(probes([e],t,lambda x:None,lambda es:reply(None,None)).items()))
        self.assertEqual(tier(t,g,p),0)
        self.assertTrue(p["no_changes_answer"])

    def test_new_reverse_can_restore_no_path(self):
        e=(1,0,"u")
        inv=lambda e:(e[1],e[0],"u")
        solve=lambda es:reply("u",1) if (0,1,"u") in es else reply(None,None)
        t=trace([e],(0,1),add,solve)
        g,p=next(iter(probes([e],t,inv,solve).items()))
        self.assertFalse(p["on_min"])
        self.assertEqual(tier(t,g,p),1)

    def test_refuse_mismatch(self):
        with self.assertRaises(ValueError):
            trace([(0,1,"u")],(0,1),add,lambda es:reply("v",1))
        with self.assertRaises(ValueError):
            trace([(0,1,"u"),(1,2,"v")],(0,2),add,lambda es:reply("p",2),cap=1)

    def test_priority(self):
        pool=[Claim("x",.2,True,False),Claim("y",.6,False,False),Claim("z",.1,False,True)]
        self.assertEqual(plan_trace(pool,dict(x=0,y=0,z=0),3),plan(pool,"H",3))
        self.assertEqual(plan_trace(pool,dict(x=1,y=2,z=0),2),("y","x"))
        with self.assertRaises(ValueError): plan_trace(pool,{},1)


class Array:
    def __init__(self,v,shape=()):
        self.v=v
        self.shape=shape
    def __getitem__(self,idx):
        return self.v(idx)
    def tolist(self):
        return self.v(None)


class Reader(unittest.TestCase):
    def test_multiple_mentions_and_slot_tie(self):
        lp=[math.log(.3),math.log(.2),math.log(.5)]
        kwargs=dict(b=0,source=0,target=1,word_index=0,slots=2,
            flat=Array(lambda i:Array(lambda _: [0.,2.,2.,0.])),
            where=Array(lambda i:1),best=Array(lambda i:2.),
            person=Array(lambda i:math.log(.5)),relation=Array(lambda i:2.-2*math.log(.5)),
            pointer=Array(lambda i:lp[i[2]]),mentions=Array(lambda i:[0,0,1][i[1]],(1,3)),
            positions=Array(lambda i:i[1]+1),edge=Array(lambda i:Array(lambda _: [.4,.6])))
        result=capture(**kwargs)
        self.assertEqual(result["tied_positions"],[(0,1),(1,0)])
        self.assertAlmostEqual(result["source"]["mentions"][0]["share_within_entity"],.6)
        kwargs["relation"]=Array(lambda i:0.)
        with self.assertRaises(ValueError): capture(**kwargs)


if __name__=='__main__':
    unittest.main()
