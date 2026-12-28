"""Independent labels, scorer, shortcut rules. Reads inputs, gold, preds only."""
import ast,json,sys
from collections import defaultdict,Counter
B=str(__import__('pathlib').Path(__file__).resolve().parents[1]) + '/'
rd=lambda f:[json.loads(l) for l in open(B+f,encoding='utf-8')]
def derive(code):
    """locate the only non-filler container mutation; concrete interpretation of guards on the path"""
    t=ast.parse(code); res=[]
    def upd(s):
        if isinstance(s,ast.Expr) and isinstance(s.value,ast.Call) and isinstance(s.value.func,ast.Attribute):
            return s.value.func.value.id,s.value.args[0].id
        if isinstance(s,(ast.Assign,ast.AugAssign)):
            g=s.targets[0] if isinstance(s,ast.Assign) else s.target
            if isinstance(g,ast.Subscript): return g.value.id,g.slice.id
    def walk(body,path):
        for s in body:
            u=upd(s)
            if u: res.append((u,list(path),s.lineno))
            if isinstance(s,ast.If):
                walk(s.body,path+[(s.test,True,s)]); walk(s.orelse,path+[(s.test,False,s)])
            elif isinstance(s,(ast.For,ast.FunctionDef)): walk(s.body,path)
    walk(t.body,[]); assert len(res)==1
    (box,key),path,line=res[0]
    def ev(e,pres):
        flip=False
        while isinstance(e,ast.UnaryOp): e=e.operand; flip=not flip
        if not isinstance(e,ast.Compare) or e.left.id!=key or e.comparators[0].id!=box: return None
        return (pres ^ isinstance(e.ops[0],ast.NotIn)) ^ flip
    def reach(p):
        o=[None if ev(g,p) is None else ev(g,p)==w for g,w,_ in path]
        return None if None in o else all(o)
    a,b=reach(True),reach(False)
    lab=0 if a is None or b is None or a==b else (1 if a else -1)
    ifs=[n for n in ast.walk(t) if isinstance(n,ast.If)]; real=max(ifs,key=lambda n:n.lineno)
    br='after' if not path or path[-1][2] is not real else ('then' if path[-1][1] else 'else')
    typ='after' if br=='after' else 'other' if lab==0 else 'octet'
    L=code.splitlines(); d=line-real.lineno-1
    el=next(i+1 for i,s in enumerate(L) if i+1>real.lineno and s.strip()=='else:')
    return dict(label=lab,branch=br,type=typ,line=line,fromif=line-real.lineno-1,fromelse=line-el-1,cond=real.test,b_after=0)
def fac(c):
    neg=isinstance(c,ast.UnaryOp); c=c.operand if neg else c
    return ('not in' if isinstance(c.ops[0],ast.NotIn) else 'in'),int(neg)
D={}
if __name__=='__main__':
  for p in ('near','far','decoy'):
    I=rd(f'eval/{p}-inputs.jsonl'); G={g['id']:g for g in rd(f'eval/{p}-gold.jsonl')}
    der={r['id']:derive(r['code']) for r in I}; D[p]=der
    bad=[i for i,v in der.items() if any(v[k]!=G[i][k] for k in('label','branch','type'))or fac(v['cond'])!=(G[i]['op'],G[i]['neg'])]
    print(p,'rows',len(I),len(G),'types',Counter(v['type'] for v in der.values()),'label mismatches',len(bad))
    for arm in sys.argv[1:] or ['E-22301','E-22302','N-22301','N-22302']:
        P={q['id']:q for q in rd(f'runs/{arm}/pred-{p}.jsonl')}; assert set(P)==set(der)
        oc=[i for i in der if der[i]['type']=='octet']; no=[i for i in der if der[i]['label']==0]
        ok=lambda i:P[i]['main']==der[i]['label']
        pc=lambda s:f'{sum(map(ok,s))}/{len(s)}={100*sum(map(ok,s))/max(1,len(s)):.1f}'
        grp=defaultdict(list)
        for i in oc: grp[G[i]['group']].append(ok(i))
        print(f' {arm} oct {pc(oc)} complete {sum(all(v) for v in grp.values())}/{len(grp)} none {pc(no)} wrongacc {sum(P[i]["main"]!=0 for i in no)} after {pc([i for i in no if der[i]["type"]=="after"])} other {pc([i for i in no if der[i]["type"]=="other"])}')
        for b in('then','else'):
            s=[i for i in oc if der[i]['branch']==b]
            print('   ',b,pc(s),'abst',sum(P[i]['main']==0 for i in s),'flip',sum(P[i]['main']==-der[i]['label'] for i in s),'auxy',dict(Counter(P[i]['y'] for i in s)),'auxx ok',sum(P[i]['x']==G[i]['x'] for i in s),
              'by d',{d:pc([i for i in s if G[i]['d']==d]) for d in sorted({G[i]['d'] for i in s})})
        s=[i for i in oc if P[i]['main']!=0]
        cons=sum(P[i]['main']==(1 if (P[i]['x']==1)==(P[i]['y']==0) else -1) for i in s if P[i]['y']<2); print('    main=xor(auxx,auxy):',cons,'/',sum(P[i]['y']<2 for i in s))
        for i in []: pass
        e=[i for i in oc if der[i]['branch']=='else']
        print('    else by d-p',{k:pc([i for i in e if G[i]['d']-G[i]['p']==k]) for k in sorted({G[i]['d']-G[i]['p'] for i in e})}, 'factor', {str(k):pc([i for i in oc if fac(der[i]['cond'])==k]) for k in [('in',0),('in',1),('not in',0),('not in',1)]})
