import unittest as ut
from types import SimpleNamespace
from bridge import Bridge, Donor, Forecast, bucket_risk, transitions, from_trace

DOM=(('a','b','c'),('x','y','z'))
def row(uid, vector, slot=0, root=None, risk=0):
    cells=[]
    for i in range(3):
        for j in range(3):
            v=vector[(i,j)[slot]]
            cells.append(Forecast(v,frozenset([slot]) if v else frozenset()))
    return Donor(uid, root or uid, tuple(cells),risk)

def system():
    return Bridge(DOM,[row('seed-a','001'), row('seed-b','001',1),
                       row('m','011'), row('n','011',1), row('u','111'),
                       row('r','011',root='m'),row('v',('0',None,'1'))])

class TestBridge(ut.TestCase):
    def setUp(self):
        self.b=system()
        self.prior=(('seed-a','0'),)
        self.menu=['n','m','u']

    def test_one_after_one(self):
        picked,s = self.b.rank(self.prior, self.menu)
        self.assertEqual(picked,'m')
        self.assertEqual(s['m']['effective'],'trace')
        self.assertNotIn(0,self.b.state(self.prior)['unique'])
        state = self.b.state(self.prior+((picked,'0'),))
        self.assertEqual(state['rules'],{0:'a'})
        self.assertEqual(len(state['alive']),3)
        self.assertEqual(state['support'][0],('m','seed-a'))
        self.assertEqual(self.b.state(self.prior+((picked,'1'),))['rules'],{0:'b'})

    def test_cold(self):
        p,s=self.b.rank((),self.menu)
        self.assertIn(p,('m','n'))
        self.assertEqual(s[p]['effective'],'trace')
        state = self.b.state(((p,'0'),))
        self.assertFalse(state['rules'])
        self.assertEqual(len(self.b.sandbox_only(state)),1)
        self.assertFalse(self.b.sandbox_only(self.b.state(((p,'1'),))))

    def test_reversal(self):
        self.assertEqual(self.b.rank(self.prior,self.menu)[0],'m')
        self.assertEqual(self.b.rank([('seed-b','0')],self.menu)[0],'n')

    def test_no_knowledge_from_unknown(self):
        state=self.b.state(self.prior+(('v','0'),))
        self.assertEqual(len(state['alive']),6)
        self.assertFalse(state['rules'])

    def test_conflict_and_retraction(self):
        evidence=self.prior+(('m','0'),)
        self.assertEqual(self.b.state(evidence)['rules'],{0:'a'})
        clash=evidence+(('u','0'),)
        self.assertTrue(self.b.state(clash)['conflict'])
        self.assertEqual(self.b.rank(clash,['n'])[0],None)
        self.assertEqual(self.b.state(evidence[:-1]),system().state(self.prior))

    def test_lineage_is_not_votes(self):
        with self.assertRaises(ValueError):
            self.b.state([('m','0'),('r','0')])
        with self.assertRaises(ValueError):
            self.b.rank(self.prior,['m','r'])
        with self.assertRaises(ValueError):
            self.b.rank([('m','0')],['r'])

    def test_confirmation_only(self):
        prior=(('m','0'),)
        self.assertEqual(self.b.state(prior)['unique'],{0:'a'})
        self.assertFalse(self.b.state(prior)['rules'])
        p,_=self.b.rank(prior,['seed-a','n'])
        self.assertEqual(p,'seed-a')

    def test_controls(self):
        for method in ('trace','admission','forecast','split','path','risk_trace'):
            p,s=self.b.rank(self.prior,self.menu,method)
            self.assertEqual((p,s),self.b.rank(self.prior,reversed(self.menu),method))
        self.assertIsNone(self.b.rank((),[])[0])
        self.assertIsNone(self.b.rank((),['u'])[0])

    def test_trace_coverage(self):
        extra = row('extra','011',0)
        b=Bridge(DOM,[*self.b.d.values(),extra])
        obs=self.prior+(('seed-b','0'),)
        _,s=b.rank(obs,['n','m','extra'])
        self.assertGreater(s['m']['trace'],s['n']['trace'])
        self.assertEqual(s['m']['forecast'],s['n']['forecast'])

    def test_support_needs_proof(self):
        r=row('f','011')
        f=Donor(r.uid,r.root,tuple(Forecast(p.answer,frozenset()) for p in r.predictions))
        b=Bridge(DOM,[*self.b.d.values(),f])
        self.assertEqual(b.state(self.prior+(('f','0'),))['rules'],{})
        self.assertEqual(b.state(self.prior+(('f','0'),),use_trace=False)['rules'],{0:'a'})

    def test_tied_derivations(self):
        a,b,c,d=(0,1,'a'),(1,3,'b'),(0,2,'c'),(2,3,'d')
        node=(0,3,'e')
        trace=SimpleNamespace(roots=(node,),outcome={'answer':'e'},
                              costs={a:1,b:1,c:1,d:1,node:2},parents={node:[(a,b),(c,d)]})
        self.assertEqual(from_trace(trace,lambda i,j: 0 if i=='a' else 1).slots,frozenset([0,1]))
        trace.outcome['answer']=None
        self.assertEqual(from_trace(trace,lambda i,j: 0),Forecast(None,frozenset()))

    def test_stable_ids_and_transitions(self):
        r=transitions({'a':'X','b':'Z','c':None,'d':'R'},dict(d='R',b='Y',c=None,a=None),
                      dict(c='X',d='S',b='Z',a='X'))
        self.assertEqual((r['net'],r['new_wrong'],r['unsupported']['new_accepts']),(1,1,1))
        with self.assertRaises(ValueError):
            transitions({'a':'X'},{'b':'X'},{'a':'X'})

    def test_smoothed_risk(self):
        self.assertGreater(bucket_risk(0,4),0)
        self.assertLess(bucket_risk(4,4),1)
        with self.assertRaises(ValueError):
            bucket_risk(4,3)

if __name__=='__main__':
    ut.main()
