import unittest
from itertools import product
from types import SimpleNamespace
from routing import rule_probes, route, disposition, support, exclusive_pick

class Choice(unittest.TestCase):
    worlds=list(product('AB','CD'))
    def plan(self, forecasts, roots=None, **kw):
        return rule_probes(self.worlds,{0:'A'},forecasts,
                           {u:u for u in forecasts} if roots is None else roots,{'used'},**kw)
    def test_only_informative(self):
        got=self.plan(dict(strong='xxyy',weak=['x','x',None,'y'],flat='xxxx',
                           other='xyxy',partial=[None,'x','y','z']))
        self.assertEqual([p.uid for p in got],['strong','weak'])
        self.assertEqual([p.score for p in got],[1,.5])
    def test_alias_or_unbound(self):
        self.assertFalse(self.plan({'alias':'xxzz','no':'xxyy'},{'alias':'used'}))
    def test_no_stale_filter(self):
        # Earlier elimination might have left AC only. AD disagrees.
        self.assertFalse(self.plan(dict(bad='xyzz')))
    def test_tie(self):
        p=dict(a='xxyy',b='xxzz')
        self.assertEqual(self.plan(p),self.plan(dict(reversed(list(p.items())))))
    def test_invalid(self):
        with self.assertRaises(ValueError):self.plan({'x':'xxx'})
        with self.assertRaises(ValueError):rule_probes(self.worlds,{0:'Z'},{},{},set())
    def test_no_promote(self):
        for a in ('RULE','FACT'):
            for b in ('YES','UNKNOWN'):
                self.assertEqual(disposition(a,b),'unchanged')
        with self.assertRaises(ValueError):disposition('STOP','NO')
        self.assertEqual(disposition('STOP',None),'unchanged')
    def test_negative(self):
        self.assertEqual(disposition('FACT','NO'),'remove_leaf_and_replay_on_copy')
        self.assertEqual(disposition('RULE','NO'),'quarantine_bundle_on_copy')
    def test_routing(self):
        self.assertEqual(route('leaf','q',True),'FACT')
        self.assertEqual(route('leaf','q',False),'RULE')
        self.assertEqual(route(None,'q',True),'RULE')
        self.assertEqual(route('leaf',None,False),'FACT')
        self.assertEqual(route(None,None,True),'STOP')
    def test_canonicalize_before_intersection(self):
        t=SimpleNamespace(roots=['z'],outcome={'answer':'x'},
              costs={'u':1,'u_inv':1,'a':1,'b':1,'z':2},
              parents={'z':[('u','a'),('u_inv','b')]})
        self.assertEqual(support(t,lambda x:x.replace('_inv','')),({'u'},{'u','a','b'}))
        self.assertEqual(support(t,lambda x:x)[0],set())
    def test_no_open_shortcut(self):
        self.assertEqual(exclusive_pick('x','y',{'u'}),'x')
        self.assertEqual(exclusive_pick('x','y',set()),'y')
        with self.assertRaises(ValueError):exclusive_pick(None,'y',set())
if __name__=='__main__':unittest.main()
