"""Replaces extra02.py. Streamed, one thread, aborts itself above 300 MB or 50 s."""
import os,time,ctypes,threading
from ctypes import wintypes as W
for k in('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'): os.environ[k]='1'
T0=time.time()
class PMC(ctypes.Structure): _fields_=[('cb',W.DWORD),('pf',W.DWORD)]+[(f'f{i}',ctypes.c_size_t) for i in range(8)]
K=ctypes.WinDLL('kernel32'); K.GetCurrentProcess.restype=W.HANDLE; K.K32GetProcessMemoryInfo.argtypes=[W.HANDLE,ctypes.POINTER(PMC),W.DWORD]
def mem():
    c=PMC(); c.cb=ctypes.sizeof(c)
    assert K.K32GetProcessMemoryInfo(K.GetCurrentProcess(),ctypes.byref(c),c.cb); return max(c.f0,c.f7)/2**20   # peak working set, commit peak
def guard():
    while True:
        if mem()>300 or time.time()-T0>50: print('ABORT guard',int(mem()),'MB',int(time.time()-T0),'s',flush=True); os._exit(3)
        time.sleep(.1)
mem(); threading.Thread(target=guard,daemon=True).start()
import sys,types,tokenize,io,keyword,builtins,random
from collections import Counter,defaultdict
import numpy as np
OM={tokenize.NL,tokenize.COMMENT,tokenize.ENDMARKER}
class U(ValueError): pass
def prepare(uid,code):
    T=[t for t in tokenize.generate_tokens(io.StringIO(code).readline) if t.type not in OM]
    if len(T)>128: raise U('unsupported length')
    off=[0]
    for l in code.splitlines(True): off.append(off[-1]+len(l))
    st={};en={};s=[]
    for i,t in enumerate(T):
        z=t.type in(tokenize.INDENT,tokenize.DEDENT,tokenize.NEWLINE); s.append(tokenize.tok_name[t.type] if z else t.string)
        if not z: st[off[t.start[0]-1]+t.start[1]]=i; en[off[t.end[0]-1]+t.end[1]]=i+1
    return types.SimpleNamespace(ids=s,st=st,en=en)
m=types.ModuleType('codereader2'); m.prepare=prepare; m.cr=types.SimpleNamespace(Unsupported=U)
m.INDEX=set(keyword.kwlist)|set(keyword.softkwlist)|{n for n in dir(builtins) if n[0]!='_'}|set("add append extend update get pop insert remove discard setdefault items keys values copy clear".split())
sys.modules['codereader2']=m; sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[1]) + '')
import gen_branch2 as g, verify02 as v
g.prep=lambda code:prepare('',code)                       # no cache
def spans(r,e):
    o=[]
    for k,f in(('cond',3),('act',0)):
        i=r['code'].index(('if ' if f else '')+r[k])+f; o.append((e.st[i],e.en[i+len(r[k])]))
    return o
g.token_spans=spans
SY=['if','else','pass','>','0','INDENT','DEDENT','NEWLINE','not']
def cues(r):
    e=prepare('',r['code']); a,b=spans(r,e)[1]; A,B=Counter(e.ids[:a]),Counter(e.ids[b:])
    mk=lambda s:''.join(t[0] for t in s if t in('if','else'))
    c={'else_before':A['else'],'else_after':B['else'],'pass_after':B['pass'],'markers_before':mk(e.ids[:a]),'markers_after':mk(e.ids[b:]),'marker_order':mk(e.ids[:a])+'|'+mk(e.ids[b:])}
    return c,np.array([A[z] for z in SY]+[B[z] for z in SY]+[a,len(e.ids)-b,1.])
for p in v.PANELS:
    I=v.rd(f'eval/{p}-inputs.jsonl'); print('replay',p,[(r['id'],r['code']) for r in g.eval_rows(p)]==[(r['id'],r['code']) for r in I],flush=True)
n=len(SY)*2+3; XX=np.eye(n); XY=np.zeros(n); tab=defaultdict(Counter); bad=0
for r in g.train_stream(800):
    bad+=v.derive(r['code'])['label']!=r['label']
    if r['type']!='octet': continue
    c,x=cues(r); y=1-2*r['y']; XX+=np.outer(x,x); XY+=x*y
    for k,z in c.items(): tab[k,z][y]+=1; tab['LABEL '+k,z][r['label']]+=1
w=np.linalg.solve(XX,XY); print('train label mismatches in first 800:',bad,flush=True)
for p in v.PANELS:
    h=defaultdict(list); G={q['id']:q for q in v.rd(f'eval/{p}-gold.jsonl')}
    for r in v.rd(f'eval/{p}-inputs.jsonl'):
        q=G[r['id']]
        if q['type']!='octet': continue
        c,x=cues(r); y=1-2*q['y']; h['counts before/after, linear'].append((x@w>0)==(y>0))
        for k,z in c.items():
            for pre,t in(('',y),('LABEL ',q['label'])):
                C=tab.get((pre+k,z),{}); a,b=C.get(1,0),C.get(-1,0); h[pre+k].append(.5 if a==b else float((a>b)==(t>0)))
    print(p,{k:round(100*float(np.mean(z)),1) for k,z in h.items()},flush=True)
print('peak MB',int(mem()),'seconds',round(time.time()-T0,1))
