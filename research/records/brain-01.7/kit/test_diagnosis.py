import unittest
from itertools import product
from diagnosis import Donor,projection,positive_gate,second,Challenge,review,surviving
W=list(product('ab','xy'))
def d(root='r',answers=('L1','L2','L3','L4'),uid='q'):
    return Donor(uid,root,answers,(frozenset([0,1]),)*4)
class Rules(unittest.TestCase):
    def test_partial_yes(self):
        u=d(answers=('A','A','B','B'))
        self.assertEqual(projection(W,surviving(W,u,'YES','A')),{0:'a'})
    def test_unknown_world(self):
        self.assertEqual(projection(W,surviving(W,d(answers=('A','B','B',None)),'YES','A')),{})
        self.assertEqual(len(surviving(W,d(),'UNKNOWN',None)),4)
    def test_term(self):
        self.assertEqual(projection(W,surviving(W,d(),'NO','L4')),{})
        self.assertEqual(projection(W,surviving(W,d(),'TERM','L1')),{0:'a',1:'x'})
    def test_two_sources(self):
        self.assertFalse(positive_gate(W,[(d(),'L1'),(d(uid='copy'),'L1')])[0])
        self.assertEqual(positive_gate(W,[(d(),'L1'),(d('r2'),'L1')])[0],{0:'a',1:'x'})
    def test_joint_refutation(self):
        neg=Challenge('v','n','s',surviving(W,d(),'NO','L1'))
        bad={0:'a',1:'x'}
        assert review(W,bad,'v',[neg],set())[0]=='DISPUTED'
        self.assertEqual(set(review(W,bad,'v',[neg],set())[1].values()),{'UNRESOLVED'})
    def test_late_and_scope(self):
        neg=Challenge('v','n','s',surviving(W,d(),'NO','L1'))
        r=lambda sc,ret:review(W,{0:'a',1:'x'},sc,[neg,neg],ret)[0]
        self.assertEqual(r('other',set()),'UNCHECKED')
        self.assertEqual(r('v',set()),'DISPUTED')
        self.assertEqual(r('v',{('v','s')}),'UNCHECKED')
    def test_conflicting_replies(self):
        self.assertEqual(review(W,{0:'a'},'v',[Challenge('v','a','r',frozenset([0])),Challenge('v','b','s',frozenset([1]))],set())[0],'CONFLICT')
    def test_choose(self):
        z=d('new',uid='zz')
        for opt in [[d(),z],[z,d()]]:
            self.assertEqual(second(W,d(),'L1',opt,{0}),z)
            self.assertIsNone(second(W,d(),'L1',opt,{0},{'new'}))
    def test_same_id_divergent(self):
        with self.assertRaises(ValueError):
            review(W,{0:'a'},'v',[Challenge('v','a','r',frozenset([0])),Challenge('v','a','r',frozenset([1]))],set())
    def test_admission_requires_evidence(self):
        def weak(root):return Donor(root,root,('L1','L2','L3','L4'),(frozenset(),)*4)
        self.assertEqual(positive_gate(W,[(weak('a'),'L1'),(weak('b'),'L1')])[0],{})
    def test_no_revocation_by_collision(self):
        with self.assertRaises(ValueError):surviving(W,d(''),'TERM','L1')
        with self.assertRaises(ValueError):review(W,{0:'z'},'v',[],set())
if __name__=='__main__':unittest.main()
