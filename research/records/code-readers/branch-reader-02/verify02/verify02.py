"""Independent verifier for Branch Reader 02. Written before reading score2.py / gen_branch2.py.
Usage: python -B verify02.py [labels] [score] [shortcuts]   (default: all). Rows are parsed, never executed."""
import ast,io,json,os,random,sys,tokenize
from collections import Counter,defaultdict
B=str(__import__('pathlib').Path(__file__).resolve().parents[1]) + '/'
PANELS=('near','far','novel'); SEEDS=(22401,22402)
rd=lambda f:[json.loads(l) for l in open(B+f,encoding='utf-8')]

def upd(s):
    if isinstance(s,ast.Expr) and isinstance(s.value,ast.Call) and isinstance(s.value.func,ast.Attribute) and s.value.func.attr=='add':
        return s.value.func.value.id,s.value.args[0].id
    if isinstance(s,ast.Assign) and isinstance(s.targets[0],ast.Subscript): return s.targets[0].value.id,s.targets[0].slice.id
def strip(e):
    f=False
    while isinstance(e,ast.UnaryOp) and isinstance(e.op,ast.Not): e=e.operand; f=not f
    return e,f
def member(e):
    """(key,container,true_when_present) or None"""
    e,f=strip(e)
    if isinstance(e,ast.Compare) and isinstance(e.ops[0],(ast.In,ast.NotIn)):
        return e.left.id,e.comparators[0].id,isinstance(e.ops[0],ast.In)^f
def ifs_in(body): return [n for s in body for n in ast.walk(s) if isinstance(n,ast.If)]
def derive(code):
    t=ast.parse(code); fn=t.body[0]; loop=[s for s in fn.body if isinstance(s,ast.For)]; assert len(loop)==1; loop=loop[0]
    found=[]
    def walk(body,path):
        for s in body:
            if upd(s): found.append((s,path))
            if isinstance(s,ast.If): walk(s.body,path+[(s,0)]); walk(s.orelse,path+[(s,1)])
    walk(loop.body,[]); assert len(found)==1; u,path=found[0]; box,key=upd(u)
    tg=[n for n in ifs_in(loop.body) if (m:=member(n.test)) and m[:2]==(key,box)]; assert len(tg)==1; tg=tg[0]
    assert tg in loop.body
    def can(pres):   # guards on anything but (key,box) are free
        return all((member(n.test)[2]==pres)==(side==0) for n,side in path if n is tg)
    a,b=can(True),can(False); lab=0 if a==b else 1 if a else -1
    side=[s for n,s in path if n is tg]; y=side[0] if side else 2
    typ='octet' if y<2 else 'other' if path else 'after'
    tops=[s for s in loop.body if isinstance(s,ast.If)]; i=tops.index(tg)
    before,after=i,len(tops)-i-1
    inner=ifs_in(tg.body)+ifs_in(tg.orelse); g=[n for n in inner if member(n.test) is None]; dn=[n for n in inner if member(n.test)]
    st=set()
    if before: st.add('S1')
    if after: st.add('S2')
    if g: st.add('S3')
    if dn: st.add('S4')
    e,f=strip(tg.test)
    return dict(label=lab,y=y,x=int(member(tg.test)[2]),type=typ,op='in' if isinstance(e.ops[0],ast.In) else 'not in',neg=int(f),
      kind='add' if isinstance(u,ast.Expr) else 'write',parts=st,cond=ast.get_source_segment(code,tg.test),act=ast.get_source_segment(code,u),
      u=sum(1 for s in fn.body if s.lineno<loop.lineno),line=u.lineno,ifline=tg.lineno,_t=(fn,loop,u,tg))
def concrete(code):
    """Own AST interpreter over one iteration, counter c an arbitrary int on entry: can the update really run when present/absent?"""
    fn,loop,u,tg=derive(code)['_t']; c=fn.args.args[3].arg; box,key=upd(u); hit={0:False,1:False}
    def val(e,v):
        if isinstance(e,ast.Constant): return e.value
        if isinstance(e,ast.Name): assert e.id==c; return v
        if isinstance(e,ast.UnaryOp): return -val(e.operand,v)
        if isinstance(e,ast.BinOp): assert isinstance(e.op,ast.Add); return val(e.left,v)+val(e.right,v)
        raise ValueError(ast.dump(e))
    for pres in (0,1):
        for other in (0,1):
            for v0 in range(-25,26):
                st=[v0]
                def run(body):
                    for s in body:
                        if s is u: hit[pres]=True
                        elif isinstance(s,ast.If):
                            m=member(s.test)
                            q=(bool(pres if m[1]==box else other)==m[2]) if m else val(s.test.left,st[0])>val(s.test.comparators[0],st[0])
                            run(s.body if q else s.orelse)
                        elif isinstance(s,ast.AugAssign): st[0]+=val(s.value,st[0])
                        elif isinstance(s,ast.Assign) and isinstance(s.targets[0],ast.Name) and s.targets[0].id==c: st[0]=val(s.value,st[0])
                run(loop.body)
    return 0 if hit[0]==hit[1] else 1 if hit[1] else -1
def parts(s): return set(s.split('+'))
def load(p):
    I=rd(f'eval/{p}-inputs.jsonl'); G={g['id']:g for g in rd(f'eval/{p}-gold.jsonl')}
    assert len({r['id'] for r in I})==len(I)==len(G) and {r['id'] for r in I}==set(G)
    return I,G,{r['id']:derive(r['code']) for r in I}
def labels():
    for p in PANELS:
        I,G,D=load(p); bad=Counter(); st=Counter(); con=Counter(); conl=Counter()
        for r in I:
            g,d=G[r['id']],D[r['id']]
            for k in ('label','x','y','type','op','neg','kind','u'): bad[k]+=g[k]!=d[k]
            if d['type']!='after' and d['type']=='octet': bad['branch']+=g['branch']!=('then','else')[d['y']]
            bad['cond']+=r['cond']!=d['cond']; bad['act']+=r['act']!=d['act']
            if parts(g['structure'])-{'S0'}!=d['parts']: st[d['type'],g['structure'],'+'.join(sorted(d['parts']))]+=1
            q=concrete(r['code']); con[d['type'],g['structure']]+=1; conl[d['type'],g['structure']]+=q!=g['label']
        print(p,'rows',len(I),'field mismatches',dict(+bad) or 'NONE'); print('  structure differences (type,gold,derived)',dict(st))
        print('  gold label contradicted by concrete reachability with counter tracked:',{k:f'{v}/{con[k]}' for k,v in conl.items() if v} or 'none')
        grp=defaultdict(list)
        for i,g in G.items(): grp[g['group']].append(D[i])
        bad8=[k for k,v in grp.items() if Counter((d['op'],d['neg'],d['y']) for d in v if d['type']=='octet')!=Counter((o,n,y) for o in('in','not in') for n in(0,1) for y in(0,1))]
        print('  groups',len(grp),'not a full octet:',len(bad8),'none types/group',Counter(tuple(sorted(d['type'] for d in v if d['type']!='octet')) for v in grp.values()))

pc=lambda n,m:f'{n}/{m}={100*n/max(m,1):.1f}%'
def score():
    A={}
    for p in PANELS:
        I,G,D=load(p); oc=[i for i in D if D[i]['type']=='octet']; no=[i for i in D if D[i]['label']==0]
        print('\n==',p)
        for s in SEEDS:
            for arm in 'ED':
                f=f'runs/{arm}-{s}/pred-{p}.jsonl'
                if not os.path.exists(B+f): print(f' {arm}-{s} MISSING'); continue
                raw=rd(f); P={q['id']:q for q in raw}
                if len(P)!=len(raw) or set(P)!=set(D) or any(q['main'] not in(-1,0,1) for q in raw): print(f' {arm}-{s} INCOMPLETE/INVALID {len(raw)} rows'); continue
                ok={i:P[i]['main']==D[i]['label'] for i in D}; g8=defaultdict(list); g4=defaultdict(list)
                for i in oc: g8[G[i]['group']].append(ok[i]); g4[G[i]['group'],D[i]['neg']].append(ok[i])
                assert all(len(v)==8 for v in g8.values()) and all(len(v)==4 for v in g4.values())
                n=sum(ok[i] for i in oc); A[arm,s,p]=(100*n/len(oc),{k:sum(v) for k,v in g8.items()})
                wa={t:pc(sum(P[i]['main']!=0 for i in no if D[i]['type']==t),sum(D[i]['type']==t for i in no)) for t in('after','other')}
                print(f' {arm}-{s} octet rows {pc(n,len(oc))} | octets {pc(sum(map(all,g8.values())),len(g8))} | quartets {pc(sum(map(all,g4.values())),len(g4))} | wrong acceptances {wa}')
                print(f'    abstain {sum(P[i]["main"]==0 for i in oc)} sign errors {sum(P[i]["main"]==-D[i]["label"] for i in oc)} | aux x {pc(sum(P[i]["x"]==D[i]["x"] for i in oc),len(oc))} y {pc(sum(P[i]["y"]==D[i]["y"] for i in oc),len(oc))}')
                by=lambda key:{str(k):pc(sum(ok[i] for i in oc if key(i)==k),sum(key(i)==k for i in oc)) for k in sorted({key(i) for i in oc})}
                print('    structure',by(lambda i:G[i]['structure']),'branch',by(lambda i:('then','else')[D[i]['y']]))
                print('    d',by(lambda i:G[i]['d']),'structure x branch',by(lambda i:(G[i]['structure'],('then','else')[D[i]['y']])))
                if p=='novel':
                    z={r['id'] for r in I if concrete(r['code'])!=D[r['id']]['label']}
                    k=[i for i in oc if i not in z]; print('    sensitivity, rows whose gold also holds concretely',pc(sum(ok[i] for i in k),len(k)))
        for s in SEEDS:
            if ('E',s,p) in A and ('D',s,p) in A:
                e,d=A['E',s,p],A['D',s,p]; ks=list(e[1]); r=random.Random(0)
                bs=sorted(sum(e[1][k]-d[1][k] for k in r.choices(ks,k=len(ks)))/len(ks)/8*100 for _ in range(4000))
                print(f'  E-D {s}: {e[0]-d[0]:+.1f} points, group bootstrap 95% [{bs[100]:+.1f},{bs[3899]:+.1f}]')
            else: print(f'  E-D {s}: n/a')
    print('\n== registered rules (amendment 2 item 7, both seeds must agree)')
    miss=[k for k in ((a,s,p) for a in 'ED' for s in SEEDS for p in PANELS) if k not in A]
    if miss: print('missing cells:',miss)
    E={(s,p):A['E',s,p][0] for s in SEEDS for p in PANELS if ('E',s,p) in A}
    val=[E.get((s,'near')) for s in SEEDS]; valid=None not in val and min(val)>=90
    print('E near >= 90 both seeds:','n/a' if None in val else valid,val)
    if None in val: return
    for p in('far','novel'):
        if any((s,p) not in E for s in SEEDS): print(p,'E missing'); continue
        e=[E[s,p] for s in SEEDS]; print(p,'scope read (E>=75):','YES' if valid and min(e)>=75 else 'no',e)
        if any(('D',s,p) not in A for s in SEEDS): print(p,'D missing, no geometry verdict'); continue
        df=[A['E',s,p][0]-A['D',s,p][0] for s in SEEDS]
        v='E not valid, no verdict' if not valid else 'induced geometry contributes' if min(df)>=10 else 'order-only better' if max(df)<=-10 else 'unresolved, not absent' if max(map(abs,df))<10 else 'inconclusive (seeds disagree)'
        print(p,'E-D',[round(x,1) for x in df],'->',v)
    if len(E)==6: print('negative (E valid, <60 on far and novel, both seeds):',valid and max(E[s,p] for s in SEEDS for p in('far','novel'))<60)

FMOD=(2,3,4,5,6,7,8)
def feats(code,d):
    L=code.splitlines(); fn,loop,u,tg=d['_t']
    T=[t for t in tokenize.generate_tokens(io.StringIO(code).readline) if t.type not in(tokenize.ENDMARKER,tokenize.NL)]
    V=[t for t in T if t.type not in(tokenize.NEWLINE,tokenize.INDENT,tokenize.DEDENT)]
    names={a.arg:n for a,n in zip(fn.args.args,('XS','S','T','C'))}; box,key=upd(u); names[key]='K'
    ab=lambda s:' '.join(names.get(t.string,t.string) for t in V if t.start[0]==s) if 1<=s<=len(L) else '-'
    ul,il=d['line'],d['ifline']; els=[i+1 for i,s in enumerate(L) if s.strip()=='else:']; iff=[i+1 for i,s in enumerate(L) if s.strip().startswith('if ')]
    pe=[i for i in els if i<ul]; pi=[i for i in iff if i<ul]; le=pe[-1] if pe else 0; fe=els[0]
    N={}; C={}
    for nm,Q in (('tok',V),('tokall',T)):
        ix=lambda ln:next(i for i,t in enumerate(Q) if t.start[0]>=ln)
        N[nm+'_total']=len(Q); N[nm+'_u']=ix(ul); N[nm+'_if']=ix(il); N[nm+'_if_u']=ix(ul)-ix(il); N[nm+'_u_end']=len(Q)-ix(ul)
        N[nm+'_lastelse_u']=ix(ul)-ix(le) if le else -1; N[nm+'_lastif_u']=ix(ul)-ix(pi[-1]); N[nm+'_if_lastelse_glob']=ix(els[-1])-ix(il)
    off=[0]
    for s in L: off.append(off[-1]+len(s)+1)
    N.update(chars=len(code),char_u=off[ul-1],char_if_u=off[ul-1]-off[il-1],char_u_end=len(code)-off[ul-1],lines=len(L),line_u=ul,line_if=il,gap_line=ul-il,
      line_u_end=len(L)-ul,lastelse_line=ul-le if le else -1,lastif_line=ul-pi[-1],firstelse_line=ul-fe,n_else=len(els),n_else_before=len(pe),n_else_after=len(els)-len(pe),
      n_if_before=len(pi),n_pass=code.count('pass'),n_pass_before=sum(s.strip()=='pass' for s in L[:ul-1]),n_pass_after=sum(s.strip()=='pass' for s in L[ul:]),indent=len(L[ul-1])-len(L[ul-1].lstrip()))
    bl=[i for i in range(1,len(L)+1) if L[i-1].strip().startswith(d['cond'] and 'if') is False and names.get(L[i-1].split()[0] if L[i-1].split() else '')=='C']
    C.update(line_before_last_else_any=ab(els[-1]-1),line_before_last_else_prior=ab(le-1) if le else '-',line_after_last_else=ab(els[-1]+1),before1=ab(ul-1),before2=ab(ul-2)+'|'+ab(ul-1),
      after1=ab(ul+1),around=ab(ul-1)+'|'+ab(ul+1),after_if=ab(il+1),before_if=ab(il-1),first_line=ab(2),last_body_line=ab(len(L)-1),first_filler=ab(bl[0]) if bl else '-',last_filler=ab(bl[-1]) if bl else '-',
      last_if_text=ab(pi[-1]),marker_seq=''.join('E' if i in els else 'I' for i in sorted(els+iff) if i<ul),marker_after=''.join('E' if i in els else 'I' for i in sorted(els+iff) if i>ul),
      kind=d['kind'],cond=ab(il))
    for a in fn.args.args[:4]: C['name_first_'+names[a.arg]]=a.arg[0]; N['name_len_'+names[a.arg]]=len(a.arg)
    C['key_first']=key[0]; N['key_len']=len(key); C['fn_first']=fn.name[0]; N['fn_len']=len(fn.name)
    F=dict(N); F.update(C)
    for k,v in N.items():
        for m in FMOD: F[f'{k}%{m}']=v%m
        F[f'{k}//3']=v//3
    return F
def fit(rows,k,tgt,x):
    t=defaultdict(Counter)
    for f,d,g in rows: t[(f[k],d['x'] if x else 0)][d[tgt]]+=1
    top=Counter(d[tgt] for _,d,_ in rows).most_common(1)[0][0]
    return {a:(c.most_common(1)[0][0] if len(c)<2 or c.most_common(2)[0][1]!=c.most_common(2)[1][1] else top) for a,c in t.items()},top
def shortcuts(panels=None):
    R=panels or {}
    if not panels:
        for p in PANELS:
            I,G,D=load(p); R[p]=[(feats(r['code'],D[r['id']]),D[r['id']],G[r['id']]['group']) for r in I if D[r['id']]['type']=='octet']
    ks=list(R['novel'][0][0]); print('\n== shortcuts, octet rows:',len(ks),'features x {label direct, label from cue + condition polarity, branch}; threshold 60%')
    splits=[('far+near->novel',R['far']+R['near'],R['novel']),('novel->far+near',R['novel'],R['far']+R['near'])]
    out=defaultdict(dict)
    for nm,a,b in splits:
        for tgt,x in(('label',0),('label',1),('y',0)):
            for k in ks:
                m,top=fit(a,k,tgt,x); h=defaultdict(list)
                for f,d,g in b: h[g].append(m.get((f[k],d['x'] if x else 0),top)==d[tgt])
                acc=100*sum(map(sum,h.values()))/len(b); mu=acc/100; gs=[sum(v)/len(v) for v in h.values()]
                se=100*(sum((q-mu)**2 for q in gs)/len(gs)/max(len(gs)-1,1))**.5
                out[('label|x' if x else tgt),k][nm]=(acc,se)
    n=0
    for (t,k),v in sorted(out.items(),key=lambda z:-min(q[0] for q in z[1].values())):
        if max(q[0] for q in v.values())>60:
            n+=1; print(f'  {t:8}{k:32}',' '.join(f'{s} {q[0]:.1f}+-{q[1]:.1f}' for s,q in v.items()),'BOTH' if min(q[0] for q in v.values())>60 else '')
    print('  cues above 60% in at least one direction:',n,'of',len(out))
if __name__=='__main__':
    want=sys.argv[1:] or ['labels','score','shortcuts']
    for w in want: {'labels':labels,'score':score,'shortcuts':shortcuts}[w]()
