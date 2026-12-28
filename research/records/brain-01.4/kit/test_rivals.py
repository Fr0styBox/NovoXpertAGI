import json,sys,unittest
from pathlib import Path
from rivals import catalogue,independent_costs,disagreeing_pairs
from choice import four_views,rank
if __name__=='__main__':
    if len(sys.argv)!=4:
        raise SystemExit('python -B test_rivals.py BRAIN014_DIR TRACE_DIR NT3_MODULE_DIR')
    sys.path[0:0]=[str(Path(p).resolve()) for p in sys.argv[1:]]
    sys.argv[1:]=[]
from bridge import Bridge,Donor,Forecast,from_trace
from trace_nt3 import trace
import kinship as kin


class Audit(unittest.TestCase):
    edges=((0,1,'son'),(1,3,'son'),(0,2,'husband'),(2,3,'grandson'))
    keys=(('child','child'),('SO','grand'))
    def run_view(self,table,es=None):
        es=self.edges if es is None else es
        q=(0,3)
        def rule(a,b):
            key=(kin.LEXICON[a][0],kin.LEXICON[b][0])
            return self.keys.index(key) if key in self.keys else None
        comp=lambda a,b:kin.compose(a,b,table)
        tr=trace(es,q,comp,lambda raw:kin.solve(raw,*q,table))
        alt=independent_costs(es,q,comp)
        return catalogue(tr,q,rule,words=kin.WORDS,reference=alt,include_dag=True),from_trace(tr,rule)

    def test_union_not_joint(self):
        x,old=self.run_view(dict.fromkeys(self.keys,'grand'))
        m=x['terms']['grandson']
        self.assertEqual(old.slots,frozenset((0,1)))
        self.assertEqual((m['masks'],m['may'],m['must'],m['union_witnessed']),([1,2],3,0,False))
        self.assertEqual(len(disagreeing_pairs(m['masks'])),1)
        self.assertEqual(len(x['dag']),5)
        json.dumps(x)

    def test_tie_is_not_no_path(self):
        x,old=self.run_view(dict(zip(self.keys,('grand','child'))))
        y,old2=self.run_view({})
        self.assertEqual((x['status'],y['status']),('tie','no_path'))
        self.assertEqual(old,old2)
        self.assertEqual(x['cheapest'],['grandson','son'])

    def test_losing_alternative(self):
        t=dict(zip(self.keys,('grand','child')))
        x,_=self.run_view(t,self.edges+((0,3,'grandson'),))
        self.assertEqual(x['answer'],'grandson')
        self.assertEqual(x['terms']['son']['cost'],2)
        self.assertEqual(x['terms']['grandson']['masks'],[0])
        self.assertIsNone(x['terms']['daughter'])

    def test_real_four_views(self):
        def solve(uid,rules):
            return self.run_view({self.keys[k]:v for k,v in rules.items()})[0]['answer']
        x=four_views(solve,'problem',{},{0:'grand',1:'grand'})
        self.assertEqual(x['pattern'],'either_sufficient')
        self.assertIsNone(x['answers']['00'])

    def test_necessary_pair(self):
        x=four_views(lambda uid,t:'z' if len(t)==2 else None,'u',{},{0:'a',1:'c'})
        self.assertEqual(x['pattern'],'both_needed')

    def test_warm_choice(self):
        def row(uid,v,j):
            return Donor(uid,uid,tuple(Forecast(v[w[j]],frozenset([j]))
                    for w in ((a,b) for a in range(3) for b in range(3))))
        b=Bridge((('a','b','c'),('x','y','z')),
                 [row('seed','001',0),row('p','011',0),row('r','111',0),row('v','011',1)])
        def solve(uid,rules):
            if uid=='r' and rules.get(0)=='a':return '1'
            return None
        args=(b,[('seed','0')],['p','v','r'])
        u,rec=rank(*args,solve)
        self.assertEqual((u,rec['mode']),('p','shadow'))
        self.assertEqual(rec['ranking']['p']['score'],[1,2])
        self.assertEqual(rank(*args,lambda uid,t:None)[1]['mode'],'fallback_original')

if __name__=='__main__': unittest.main()
