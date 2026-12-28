import sys; sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[1]) + '')
sys.path.insert(1,str(__import__('pathlib').Path(__file__).resolve().parents[1]) + '/verify01')
import torch; torch.set_num_threads(1)
import gen_branch as g
from verify import rd,derive
from collections import Counter,defaultdict
prep=lambda r:g.c2.prepare(r['id'],r['code'])
key=lambda e:(tuple(e.symbols),tuple(dict((k,i) for i,k in enumerate(dict.fromkeys(x for x in e.alias_keys if x))).get(x) for x in e.alias_keys))
tr=g.train_stream(3200); T=set();S=set();pos=defaultdict(Counter);mx=0
def lab(r): return ('then','else','after')[r['y']]
for r in tr:
    e=prep(r); T.add(key(e)); S.add(tuple(e.symbols)); a=g.token_spans(r,e)[1][0]; pos[a][lab(r)]+=1; mx=max(mx,len(e.ids))
print('train distinct structures',len(T),'max len',mx,'update start range',min(pos),max(pos))
relT=defaultdict(Counter)
for p in('near','far','decoy'):
    I=rd(f'eval/{p}-inputs.jsonl'); G={x['id']:x for x in rd(f'eval/{p}-gold.jsonl')}
    es=[(r,prep(r)) for r in I]
    P=[g.token_spans(r,e)[1][0] for r,e in es]
    print(p,'structure in train',sum(key(e) in T for _,e in es),'/',len(es),'update pos',min(P),max(P),'unseen pos',sum(a not in pos for a in P),'len>trainmax',sum(len(e.ids)>mx for _,e in es))
# lookup: abs pos only -> branch ; and window(+-3) + pos
def win(r,e):
    a,b=g.token_spans(r,e)[1]; s=['^']*3+list(e.symbols)+['$']*3; return tuple(s[a:a+3]+s[b+3:b+6])
for nm,f in {'pos':lambda r,e:g.token_spans(r,e)[1][0],'window':win,'window+pos':lambda r,e:(win(r,e),g.token_spans(r,e)[1][0]),
  'else-before-update':lambda r,e:'else' in e.symbols[:g.token_spans(r,e)[1][0]],
  }.items():
    M=defaultdict(Counter)
    for r in tr: M[f(r,prep(r))][lab(r)]+=1
    for p in('near','far','decoy'):
        I=rd(f'eval/{p}-inputs.jsonl'); n=c=u=0
        for r in I:
            d=derive(r['code'])
            if d['type']!='octet': continue
            k=f(r,prep(r)); n+=1; u+=k not in M; c+=k in M and M[k].most_common(1)[0][0]==d['branch']
        print(' rule',nm,p,f'{100*c/n:.1f}% of octet (branch oracle cond), unseen key {u}/{n}')
