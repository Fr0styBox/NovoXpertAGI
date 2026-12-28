import unittest as u
from itertools import permutations
from safeguards import Root,Receipt,snapshot,live_witnesses,choose_premise,decide_after_check

a,b,c,d=Root('s','r1'),Root('s','r2'),Root('s','r3'),Root('other','r1')
rows=[Receipt('old',a,'v'),Receipt('copy',a,'v'),Receipt('independent',b,'w'),
      Receipt('unrelated',d,'y'),Receipt('third',c,'z')]

class Test(u.TestCase):
    def test_old_original_and_new_alias(self):
        for ordered in permutations(rows):
            self.assertEqual(snapshot(ordered,[a])[0],{b:'w',d:'y',c:'z'})
        self.assertNotIn(a,snapshot(rows+[Receipt('later',a,'v')],[a])[0])
    def test_copy_not_quorum(self):
        active,_=snapshot(rows,[])
        self.assertFalse(live_witnesses('s',[[a,a]],active))
    def test_independent_support_survives(self):
        active,_=snapshot(rows,[a])
        self.assertEqual(live_witnesses('s',[[a,b],[b,c]],active),{frozenset([b,c])})
    def test_no_splicing(self):
        active,_=snapshot(rows,[a])
        self.assertFalse(live_witnesses('s',[[a,b],[a,c]],active))
    def test_populated_scope(self):
        active,_=snapshot(rows,[a])
        self.assertIn(d,active)
        self.assertFalse(live_witnesses('s',[[b,d]],active))
    def test_conflict(self):
        active,bad=snapshot(rows+[Receipt('x',a,'different')],[])
        self.assertNotIn(a,active)
        self.assertEqual(bad,{a})
    def test_missing_origin(self):
        with self.assertRaises(ValueError): Root('s','')
    def test_colliding_alias(self):
        with self.assertRaises(ValueError):snapshot(rows+[Receipt('old',b,'v')],[])
    def test_precise_contrast(self):
        self.assertEqual(choose_premise({'a','b'},{'a','b'},{'b'},{'b','c'}),'a')
        self.assertIsNone(choose_premise({'a'},{'a','b'},{'a'},{'a','z'}))
    def test_policy(self):
        self.assertIsNone(decide_after_check('old','new',True,'old','new'))
        self.assertIsNone(decide_after_check('old','new',False,None,'third'))
        self.assertIsNone(decide_after_check('old','new',False,None,None))
        self.assertEqual(decide_after_check('old','new',False,'old','old'),'old')
        self.assertEqual(decide_after_check('old','new',False,None,'new'),'new')
if __name__=='__main__':u.main()
