import unittest
from pilot_tools import choose,proof_control,simulated_reply,verify,outcomes

class Tests(unittest.TestCase):
    def seq(self,policy,count,urgent):
        h=[str(i) for i in range(25)]
        tiers={x:int(int(x)>=25-urgent) for x in h}
        t=sorted(h,key=lambda x:-tiers[x])
        used=set()
        routes=[]
        for turn in range(1,count+1):
            item,route=choose(h,t,tiers,used,turn,policy)
            self.assertNotIn(item,used)
            used.add(item)
            routes.append(route)
        return routes

    def test_transfer_unused_slots(self):
        self.assertEqual(self.seq("T",25,9).count("H"),16)
        self.assertEqual(self.seq("T",25,20).count("H"),5)

    def test_reservation(self):
        self.assertEqual(self.seq("Mix",25,20).count("T"),15)
        self.assertEqual(self.seq("Mix",25,0),["H"]*25)
        self.assertEqual(self.seq("Mix",10,22),self.seq("Mix",25,22)[:10])

    def test_matched_pools(self):
        with self.assertRaises(ValueError):
            choose(["a"],["b"],{"b":1},[],1,"T")

    def test_same_query_control(self):
        self.assertEqual(proof_control(["a","b","c"],dict(a=False,b=True,c=True)),("b","c","a"))

    def test_replay_and_common_error(self):
        for r in range(250):
            kw=dict(story="s",claim="x",replica=r)
            x=simulated_reply(True,checker="A",rate=.05,**kw)
            self.assertEqual(x,simulated_reply(True,checker="A",rate=.05,**kw))
            self.assertEqual(x,simulated_reply(True,checker="B",rate=.05,shared=True,**kw))
            if not x:
                self.assertFalse(simulated_reply(True,checker="A",rate=.10,**kw))
            self.assertFalse(simulated_reply(False,checker="B",rate=0,**kw))

    def test_negative_is_not_missing(self):
        r=verify(False,changes_decision=True,require_second=True,second=False)
        self.assertIs(r.applied,False)
        self.assertEqual(r.calls,2)

    def test_no_change_when_disputed(self):
        for other in (None,False):
            r=verify(True,changes_decision=True,require_second=True,second=other)
            self.assertIsNone(r.applied)
            self.assertEqual(r.calls,1 if other is None else 2)
        r=verify(True,changes_decision=True,require_second=True,second=True,shared=True)
        self.assertIsNone(r.applied)

    def test_unnecessary_check(self):
        with self.assertRaises(ValueError):
            verify(False,changes_decision=False,require_second=True,second=True)

    def test_future(self):
        self.assertEqual(outcomes(['a','b','c'],['a','d',None]),('correct','wrong','open'))
        with self.assertRaises(ValueError): outcomes(['a','b','c'],['a'])
if __name__=='__main__':
    unittest.main()
