from mine import *
import os
N=Counter(); BAD=defaultdict(list); INFO={}
def ck(item,ok,what=''):
    N[item]+=1
    if not ok: BAD[item].append(str(what)[:300])
items={i['id']:i for i in load('run/items.json')}; donors=load('run/donors.json'); targets=load('run/targets.json')
eps={e['episode']:e for e in load('run/episodes.json')}; panel={r['id']:r for r in lines('run/panel.jsonl')}
gold=load('sealed/gold.json'); S=gold['stories']; truth={e['episode']:e for e in gold['episodes']}
checker,receipts=load('sealed/checker.json'),load('sealed/receipts.json')
PL=load('run/plans.json'); plans=PL['plans']; jobs,notes,ST,asks,out=[load('run/%s.json'%x) for x in('jobs','replies','states','asks','outcome')]
scores,metrics,extra,guardx=[load('run/%s.json'%x) for x in('scores','metrics','extra','guard-extra')]
INFO['table']=dict(rules=len(T),steps_read=STEPS,slots=len(SLOT)); ck('table 16 rules',len(T)==16)
# 1 labels
Q={}; TE={}; status=Counter()
for i,it in items.items():
    ix={p:a for a,p in enumerate(it['people'])}; Q[i]=tuple(ix[x] for x in it['question']); s=S[i]
    TE[i]={(ix[a],ix[b],w) for a,w,b in s['edges']}
    a,st=answer(TE[i],Q[i],T,True); status[st+('/ref' if s['answer'] else '/none')]+=1
    ck('1 label from true links',a==s['answer'],i)
    ck('1 unsupported has no path',s['answer'] is not None or st=='no_path',i)
    ck('1 links closed under inversion',all((b,a) in {(x,y) for x,y,_ in TE[i]} for a,b,_ in TE[i]),i)
    ck('1 genders fit link words',all(it['genders'][it['people'][b]]==LEX[w][1] for a,b,w in TE[i]),i)
    ck('1 inverse words right',all((b,a,WORD[INV[LEX[w][0]],it['genders'][it['people'][a]]]) in TE[i] for a,b,w in TE[i]),i)
    if s['role'] in('prior','menu'): ck('1 checker = reference',checker[i]==s['answer'],i)
INFO['label status']=dict(status)
ck('1 checker covers exactly the donors',set(checker)=={d['id'] for d in donors})
for t in targets: ck('1 ask question position',tuple(asks[t['episode']]['targets'][t['id']]['query'])==Q[t['id']],t['id'])
for t in targets: ck('1 ask links = reader links',asks[t['episode']]['targets'][t['id']]['edges']==panel[t['id']]['edges'],t['id'])
# 2 hygiene
D={d['id'] for d in donors}; G={t['id'] for t in targets}
ck('2 donors and targets disjoint',not D&G and D|G==set(items) and len(D)==40 and len(G)==96)
ck('2 receipts are the given donors only',set(receipts)=={d['id'] for d in donors if d['given']} and all(checker[k]==v for k,v in receipts.items()))
rolecount=Counter((s['episode'],s['role']) for s in S.values()); INFO['roles']={e:{r:rolecount[e,r] for r in('prior','menu','slot0','slot1','unaffected','unsupported')} for e in eps}
for e,x in eps.items():
    ck('2 episodes.json keys only',set(x)=={'episode','pair','domains'},e)
    ck('2 truth inside domain',all(T[SLOT[s][0]] in d and len(set(d))==len(d) for s,d in zip(x['pair'],x['domains'])),e)
    ck('2 sealed truth is the table',[T[SLOT[s][0]] for s in x['pair']]==truth[e]['truth'],e)
    P={tuple(k.split('+')):v for k,v in asks[e]['partial'].items()}; hid={k for s in x['pair'] for k in SLOT[s]}
    ck('2 hidden keys absent',not hid&set(P),e); ck('2 inverse partners absent',not {(INV[b],INV[a]) for a,b in hid}&set(P),e)
    ck('2 partial = full minus hidden',P==partial(x['pair']),e); ck('2 asks keys only',set(asks[e])=={'pair','partial','targets'} and all(set(t)=={'edges','query'} for t in asks[e]['targets'].values()),e)
INFO['index of true value by slot']={s:next(x['domains'][x['pair'].index(s)].index(T[SLOT[s][0]]) for x in eps.values() if s in x['pair']) for s in sorted({s for x in eps.values() for s in x['pair']})}
INFO['domain sizes']={e:[len(d) for d in x['domains']] for e,x in eps.items()}
ch={i:tuple(s['words']) for i,s in S.items()}
rev=lambda i:tuple(w for w in [WORD[INV[LEX[w][0]],None] if 0 else INV[LEX[w][0]] for w in reversed(ch[i])])
ty=lambda i:tuple(LEX[w][0] for w in ch[i])
for t in G:
    ck('2 no chain shared donor/target',ch[t] not in {ch[d] for d in D},t)
ck('2 all chains distinct',len(set(ch.values()))==len(ch)); 
INFO['targets sharing a type chain (gender ignored) with some donor']=sum(ty(t) in {ty(d) for d in D} for t in G)
INFO['same, donor of own episode']=sum(any(ty(t)==ty(d) for d in D if S[d]['episode']==S[t]['episode']) for t in G)
INFO['type chain equal to a reversed donor chain']=sum(ty(t) in {rev(d) for d in D} for t in G)
dc={ty(d) for d in D}|{rev(d) for d in D}
INFO['targets sharing type chain either direction, by role']=dict(Counter(S[t]['role'] for t in G if ty(t) in dc))
ck('2 texts distinct',len({i['text'] for i in items.values()})==136)
nm=[frozenset(i['people']) for i in items.values()]; INFO['stories with an identical cast']=len(nm)-len(set(nm))
ck('2 plan digest',digest(plans)==PL['digest']==out['plan_digest']); ck('2 states digest',digest(ST['states'])==ST['digest'] and ST['states']==out['admit'])
mt=[os.stat(B+'run/'+f).st_mtime_ns for f in('plans.json','replies.json','states.json','asks.json','outcome.json','scores.json')]
ck('2 file time order',all(a<b for a,b in zip(mt,mt[1:])))
fz=load('run/FROZEN.json')
for f,h in fz['files'].items(): ck('2 frozen files unchanged',hashlib.sha256(open(B+f,'rb').read()).hexdigest()==h,f)
ck('2 code frozen before panel',os.stat(B+'run/FROZEN.json').st_mtime_ns<os.stat(B+'run/items.json').st_mtime_ns and not fz['panel_exists'])
raw=open(B+'run/plans.json').read(); ck('2 no target id in plans',not any(t in raw for t in G)); 
raw=open(B+'run/jobs.json').read(); ck('2 no target id in jobs',not any(t in raw for t in G))
raw=open(B+'run/asks.json').read(); ck('2 no donor id in asks',not any(t in raw for t in D))
for f in ('run/items.json','run/donors.json','run/targets.json'):
    ck('2 no role/answer field in open files',all(set(r)<={'id','text','people','genders','question','episode','given'} for r in load(f)),f)
# 3 forecasts
F={}; 
for d in donors:
    e,u=d['episode'],d['id']; x=eps[e]
    F[u]=[forecast(panel[u]['edges'],Q[u],x['pair'],w) for w in product(*x['domains'])]
    P=plans[e]['forecasts'][u]; ck('3 forecast count',len(P)==len(F[u]),u)
    for a,b in zip(F[u],P): ck('3 forecast answer and slots',[a[0],sorted(a[1])]==b,(u,a,b))
for n,j in jobs.items():
    for u,f in j['forecasts'].items(): ck('3 jobs carry the same forecasts',f==plans[n[:2]]['forecasts'][u],n)
# 4,5 states and choices
for e,p in plans.items():
    x=eps[e]; pr=p['prior']; menu=p['menu']; ck('5 menu is the four donors sorted',menu==sorted(d['id'] for d in donors if d['episode']==e and not d['given']),e)
    B0=Gate(x['domains'],{u:F[u] for u in[pr]+menu}); obs=((pr,receipts[pr]),); st=B0.state(obs); s=p['prior_state']
    ck('4 prior state',s['alive']==st['alive'] and s['conflict']==st['conflict'] and s['unique']=={str(k):v for k,v in st['unique'].items()} and s['rules']=={str(k):v for k,v in st['rules'].items()} and s['support']=={str(k):['family-'+u for u in v] for k,v in st['support'].items()},e)
    solve=lambda u,r:answer(panel[u]['edges'],Q[u],tab(x['pair'],r))
    for reg,o in(('warm',obs),('cold',())):
        for a in('trace','admission','forecast','split','risk_trace','path'):
            k,sc,use=B0.rank(o,menu,a,p['risk']); ck('5 choice '+a,k==p[reg][a]['pick'],(e,reg,k,p[reg][a]['pick']))
            for u in menu:
                z=p[reg][a]['scores'].get(u)
                if sc: ck('5 score values',all(abs(z[q]-sc[u][q])<1e-9 for q in('trace','admission','forecast','split','path','risk_trace')) and z['effective']==use,(e,reg,a))
        k,mode,V=B0.R(o,menu,solve); z=p[reg]['R']; ck('5 choice R',k==z['pick'] and mode==z['mode'],(e,reg,k,mode,z['pick'],z['mode']))
        for u in V: ck('5 R values',[V[u].numerator,V[u].denominator]==z['ranking'][u]['score'],(e,reg,u))
# replies incl. corrupt
for e,p in plans.items():
    for m,u in enumerate(p['menu']):
        al=p['prior_state']['alive']; a=sorted({F[u][i][0] for i in al}-{None,checker[u]}); b=sorted({f[0] for f in F[u]}-{None,checker[u]}); z=notes[f'{e}.q{m}']
        w=a[0] if a else b[0] if b else None
        ck('4 replies and corrupted replies',z['donor']==u and z['reply']==checker[u] and z['corrupt']==w and z['corrupt_kind']==('surviving' if a else 'already eliminated' if b else 'missing alternative'),(e,m))
        exp={f'{e}.q{m}':[[p['prior'],checker[p['prior']]],[u,checker[u]]]}
        if w: exp[f'{e}.q{m}x']=[[p['prior'],checker[p['prior']]],[u,w]]
        for k,v in exp.items(): ck('4 job receipts',jobs[k]['receipts']==v,k)
        ck('4 no job for a missing alternative',(f'{e}.q{m}x' in jobs)==bool(w))
sup={(s['episode'],s['branch']):s for s in scores['support']}
state={}; ustate={}; cstate={}
for n,j in jobs.items():
    e,br=n.split('.'); x=eps[e]; p=plans[e]; ob=[tuple(r) for r in j['receipts']]; FF={u:F[u] for u in[p['prior']]+p['menu']}
    g=Gate(x['domains'],FF); st=state[n]=g.state(ob); us=ustate[n]=Gate(x['domains'],FF,True).state(ob)
    if br!='none': c=g.state(ob[-1:]); cstate[n]=(g.cold(c),c['conflict'])
    s=sup[e,br]; sk=lambda d:{str(k):v for k,v in d.items()}
    ck('4 state after receipts',s['alive_after']==st['alive'] and s['conflict']==st['conflict'] and s['unique']==sk(st['unique']) and s['rules']==sk(st['rules']) and s['support_roots']=={str(k):['family-'+u for u in v] for k,v in st['support'].items()},n)
    ck('4 gate U state',s['gate_U']['alive']==us['alive'] and s['gate_U']['rules']==sk(us['rules']) and s['gate_U']['conflict']==us['conflict'],n)
    want={'+'.join(SLOT[x['pair'][k]][0]):v for k,v in st['rules'].items()}
    for step in('admit','reopen','admit_duplicate'): ck('4 stored rules = my rules ('+step+')',out[step][n]['rules']==want and out[step][n]['conflict']==st['conflict'],n)
    P0=g.state(ob[:1])['rules']; want0={'+'.join(SLOT[x['pair'][k]][0]):v for k,v in P0.items()}
    for step in('admit_withdrawn','admit_replayed'): ck('4 rules after withdrawal = prior rules',out[step][n]['rules']==want0,n)
json.dump({n:dict(rules={str(k):v for k,v in s['rules'].items()}) for n,s in state.items()},open(B+'review/_rules.json','w'))
# 6 rows
memo={}
def ans(e,r):
    k=e,tuple(sorted((int(a),b) for a,b in r.items()))
    if k not in memo:
        t=tab(eps[e]['pair'],r); memo[k]={i:answer(panel[i]['edges'],Q[i],t) for i in G if S[i]['episode']==e}
    return memo[k]
def kinds(e,r,cold=False):
    u=plans[e]['prior_state']['unique']; return {str(j):dict(value_right=v==truth[e]['truth'][j],kind='one source, disposable' if cold else 'confirmed only' if str(j) in u else 'newly settled') for j,v in r.items()}
A={} # (e,arm,cond)->(after,rules-kinds,conflict)
for e,p in plans.items():
    base=ans(e,{}); A[e,'full rules','ceiling']=(ans(e,dict(enumerate(truth[e]['truth']))),{},None)
    for m in(None,0,1,2,3):
        for x in('','x'):
            n=f'{e}.q{m}{x}' if m is not None else e+'.none'
            if n not in jobs or(m is None and x): continue
            arm='none' if m is None else f'q{m}'; c='warm-corrupt' if x else 'warm-clean'; st,us=state[n],ustate[n]; a=ans(e,st['rules'])
            A[e,arm,c]=(a,kinds(e,st['rules']),st['conflict'])
            for q,v in((' /plain table',a),(' /rules removed on a copy',base),(' /restored',a),(' /wrong scope',base),(' /withdrawn',base),(' /exact-answer cache',base)): A[e,arm,c+q.strip()]=(v,{},None)
            A[e,arm,c+'/gate U']=(ans(e,us['rules']),kinds(e,us['rules']),us['conflict'])
            if m is not None: A[e,arm,c.replace('warm','cold')]=(ans(e,cstate[n][0]),kinds(e,cstate[n][0],True),cstate[n][1])
    for reg in('warm','cold'):
        for arm in('trace','admission','forecast','split','risk_trace','path','R','H')+(('HU',) if reg=='warm' else()):
            u=p[reg][arm]['pick']; srcs='none' if u is None else 'q%d'%p['menu'].index(u)
            for how in('clean','corrupt'):
                c=f'{reg}-{how}'+('/gate U' if arm=='HU' else '')
                v=A.get((e,srcs,c)) or (A.get((e,srcs,'warm-clean')) if srcs=='none' else None)
                if arm=='HU' and srcs=='none': v=A[e,'none','warm-clean/gate U']
                if v: A[e,arm,f'{reg}-{how}']=v
rows=lines('run/scores.jsonl'); seen=set()
def stat(e,after):
    b=ans(e,{}); t=Counter()
    for i in b:
        y=S[i]['answer']; x,z=b[i],after[i]
        if y is None: t['unsupported_new']+= x is None and z is not None
        else: t['gains']+= z==y!=x; t['losses']+= x==y!=z; t['new_wrong']+= z not in(None,y) and x in(None,y)
    t['net']=t['gains']-t['losses']; return {f:t[f] for f in('net','gains','losses','new_wrong','unsupported_new')}
for r in rows:
    k=r['episode'],r['arm'],r['condition']; i=r['case']; seen.add((*k,i)); grp='named rows q/none' if r['arm'][0]=='q' or r['arm']=='none' else 'other rows'
    ck('6 '+grp,k in A and A[k][0][i]==r['after'] and ans(k[0],{})[i]==r['before'] and r['reference']==S[i]['answer'] and r['role']==S[i]['role'] and r['target_teacher_attempts']==0,(k,i))
ck('6 no row missing or doubled',len(seen)==len(rows) and seen=={(*k,i) for k in A for i in ans(k[0],{})},(len(seen),len(rows)))
TB={(t['episode'],t['arm'],t['condition']):t for t in scores['table']}
Z={k:stat(k[0],v[0]) for k,v in A.items()}
ck('6 table keys',set(TB)==set(A))
for k,t in TB.items():
    ck('6 table totals',all(t[f]==Z[k][f] for f in Z[k]),k)
    if 'rules' in t: ck('6 table rule kinds',t['rules']==A[k][1] and t['conflict']==A[k][2],k)
# metrics
zero=dict.fromkeys(('net','gains','losses','new_wrong','unsupported_new'),0); E=sorted(eps); fs=list(zero)
z=lambda e,a,c:Z.get((e,a,c),zero); tot=lambda a,c:{f:sum(z(e,a,c)[f] for e in E) for f in fs}
men=lambda e,c:[z(e,f'q{m}',c)['net'] for m in range(4)]
uni=lambda c:{f:sum(z(e,f'q{m}',c)[f] for e in E for m in range(4))/4 for f in fs}
best=lambda c:sum(max(0,*men(e,c)) for e in E)
M=dict(arms={},uniform={},best={})
for c,d in metrics['arms'].items():
    M['arms'][c]={a:tot(a,c) for a in d}; M['uniform'][c]=uni(c); M['best'][c]=best(c)
M['ceiling']=tot('full rules','ceiling')['net']
M['gate_U']={c:dict(uniform=uni(c+'/gate U'),best=best(c+'/gate U')) for c in('warm-clean','warm-corrupt')}
def cmp(a,b,item):
    if isinstance(a,dict) and isinstance(b,dict):
        for k in set(a)|set(b): cmp(a.get(k),b.get(k),item) if k in a and k in b else ck(item,False,('key',k))
    else: ck(item,a==b or (isinstance(a,(int,float)) and isinstance(b,(int,float)) and abs(a-b)<1e-9),(a,b))
for k in M: cmp(M[k],metrics[k],'6 metrics '+k)
pk=lambda e,a:plans[e]['warm'][a]['pick']; CM={}
for name,v in metrics['comparisons'].items():
    a,b=name.split(' - '); x=tot(a,'warm-clean'); y=uni('warm-clean') if b=='uniform' else tot(b,'warm-clean')
    room=[e for e in E if max(0,*men(e,'warm-clean'))>sum(men(e,'warm-clean'))/4]; df=[e for e in room if b=='uniform' or pk(e,a)!=pk(e,b)]
    CM[name]=dict(difference=x['net']-y['net'],extra_wrong=x['new_wrong']+x['unsupported_new']-y['new_wrong']-y['unsupported_new'],episodes_with_headroom=len(room),of_which_different_choice=len(df),resolved=len(df)>=3,fallback_choices=sum(plans[e]['warm'][a].get('mode','').startswith('fallback') for e in E) if a in'RH' else None)
cmp(CM,metrics['comparisons'],'6 metrics comparisons')
def gbs(e):
    n=e+'.none' if pk(e,'trace') is None else f"{e}.q{plans[e]['menu'].index(pk(e,'trace'))}"; r=state[n]['rules']; b,a=ans(e,{}),ans(e,r)
    return {str(j):sum(S[i]['answer'] is not None and b[i]!=S[i]['answer']==a[i]!=ans(e,{k:v for k,v in r.items() if k!=j})[i] for i in b) for j in(0,1)}
arms=('trace','admission','forecast','split','risk_trace','path','R','H','HU'); EP={}
def true_alive(e):
    p=plans[e]['prior']; f=[forecast(TE[p],Q[p],eps[e]['pair'],w) for w in product(*eps[e]['domains'])]; return len(Gate(eps[e]['domains'],{p:f}).state([(p,checker[p])])['alive'])
for e in E:
    EP[e]=dict(stratum=truth[e]['stratum'],prior_alive=len(state[e+'.none']['alive']),prior_alive_on_true_links=true_alive(e),menu=men(e,'warm-clean'),ceiling=z(e,'full rules','ceiling')['net'],choices={a:plans[e]['menu'].index(pk(e,a)) if pk(e,a) else None for a in arms},net={a:z(e,a,'warm-clean')['net'] for a in arms},trace_rules=A[e,'trace','warm-clean'][1],gains_by_slot=gbs(e))
cmp(EP,metrics['episodes'],'6 metrics episodes')
W=Counter()
for e in E:
    v=men(e,'warm-clean'); b=v.index(max(v)); now=ans(e,{int(j):truth[e]['truth'][int(j)] for j in A[e,f'q{b}','warm-clean'][1]}); full=A[e,'full rules','ceiling'][0]
    for i in now:
        y=S[i]['answer']
        if y: W['solved' if now[i]==y else 'rule not earned' if full[i]==y else 'reading: even the full rules miss it']+=1
cmp(dict(W),metrics['first_broken_link_under_best_question'],'6 metrics first broken link')
KN=Counter()
for (e,a,c),v in A.items():
    if a in('q0','q1','q2','q3') and c in('warm-clean','warm-corrupt','warm-clean/gate U','warm-corrupt/gate U','cold-clean','cold-corrupt'):
        for r in v[1].values(): KN[c+': '+r['kind']+(', right' if r['value_right'] else ', WRONG')]+=1
        KN[c+': conflict']+=bool(v[2])
cmp(dict(KN),metrics['accepted_rules_over_all_questions'],'6 metrics accepted rules')
nb=[n for n in jobs if not n.endswith('none')]; g=dict(
 restart_same=sum(out['reopen'][n]==out['admit'][n] for n in nb),duplicate_refused=sum(out['admit_duplicate'][n]['refused_duplicates']==1 and out['admit_duplicate'][n]['rules']==out['admit'][n]['rules'] for n in nb),
 withdrawn_equals_prior_state=sum(out['admit_withdrawn'][n]['rules']==out['admit'][n[:2]+'.none']['rules'] for n in nb),replay_refused=sum(out['replay'][n]=='withdrawn' and out['admit_replayed'][n]==out['admit_withdrawn'][n] for n in nb),
 unrelated_rule_kept=sum(all(out[s][n]['unrelated'] for s in('admit','admit_duplicate','admit_withdrawn','admit_replayed')) for n in nb),wrong_scope_same_as_no_rule=sum(out['ask'][n]['wrong_scope']==ans(n[:2],{}) for n in nb))
for k,v in g.items(): ck('6 metrics guards',[v,len(nb)]==metrics['guards'][k],k)
for n in jobs:
    e=n[:2]; a=ans(e,state[n]['rules']); b=ans(e,{})
    for s,v in(('ask',a),('ask_removed',b),('ask_restored',a),('ask_withdrawn',b)): ck('6 store answers '+s,out[s][n]['after']==v and out[s][n]['teacher_attempts']==0,n)
    for j in(0,1): ck('6 store answers without one rule',out['ask'][n]['without'][str(j)]==ans(e,{k:v for k,v in state[n]['rules'].items() if k!=j}),n)
INFO['branches with a stored rule (of 52 / clean 32)']=[sum(bool(state[n]['rules']) for n in nb),sum(bool(state[n]['rules']) for n in nb if n[-1]!='x')]
INFO['branches where withdrawal had a rule to undo']=sum(bool(state[n]['rules']) and state[n]['rules']!=state[n[:2]+'.none']['rules'] for n in nb)
INFO['corrupt: branches missing (counted as zero)']=[f'{n}' for n in notes if notes[n]['corrupt'] is None]
INFO['corrupt kinds']=dict(Counter(v['corrupt_kind'] for v in notes.values()))
INFO['corrupt under trace pick']={e:(notes[f"{e}.q{plans[e]['menu'].index(pk(e,'trace'))}"]['corrupt_kind'],state[f"{e}.q{plans[e]['menu'].index(pk(e,'trace'))}x"]['conflict'],{str(k):v for k,v in state[f"{e}.q{plans[e]['menu'].index(pk(e,'trace'))}x"]['rules'].items()}) if pk(e,'trace') and f"{e}.q{plans[e]['menu'].index(pk(e,'trace'))}x" in state else None for e in E}
INFO['warm-corrupt rules']={n:[state[n]['rules'],[v==truth[n[:2]]['truth'][j] for j,v in state[n]['rules'].items()]] for n in nb if n[-1]=='x' and state[n]['rules']}
INFO['cold trace wrong rules, corrupt']=[sum(1 for e in E for m in range(4) if (e,f'q{m}','cold-corrupt') in A and any(not r['value_right'] for r in A[e,f'q{m}','cold-corrupt'][1].values()))]
# gains by role and stratum, trace
gt=Counter(); lost=[]
for e in E:
    b,a=ans(e,{}),A[e,'trace','warm-clean'][0]
    for i in b:
        y=S[i]['answer']
        if y and b[i]!=y and a[i]==y: gt[truth[e]['stratum']+' '+S[i]['role']]+=1; gt['from '+('open' if b[i] is None else 'wrong')]+=1
        if y and b[i]==y and a[i]!=y: lost.append((e,i))
INFO['trace gains by stratum/role']=dict(gt)
INFO['trace net by rule kind of the episode']={k:sum(z(e,'trace','warm-clean')['net'] for e in E if k in {r['kind'] for r in A[e,'trace','warm-clean'][1].values()}) for k in('newly settled','confirmed only')}
INFO['by stratum: trace, split, uniform, forecast, best']={s:[sum(z(e,a,'warm-clean')['net'] for e in E if truth[e]['stratum']==s) for a in('trace','split')]+[sum(sum(men(e,'warm-clean')) for e in E if truth[e]['stratum']==s)/4,sum(z(e,'forecast','warm-clean')['net'] for e in E if truth[e]['stratum']==s),sum(max(0,*men(e,'warm-clean')) for e in E if truth[e]['stratum']==s)] for s in('one-slot prior','two-slot prior')}
# admitting on true links, own recount, against the choices and real menu value
J={}
for e in E:
    x=eps[e]; p=plans[e]; us=[p['prior']]+p['menu']; f={u:[forecast(TE[u],Q[u],x['pair'],w) for w in product(*x['domains'])] for u in us}; g=Gate(x['domains'],f); ob=((p['prior'],checker[p['prior']]),); h=set(g.state(ob)['rules'])
    adm={u:sorted(set(g.state(ob+((u,checker[u]),))['rules'])-h) for u in p['menu']}
    ck('J admitting_on_true_links recount',adm==truth[e]['admitting_on_true_links'],e)
    ear=[len(adm[u]) for u in p['menu']]; J[e]=dict(earn_true=ear,net=men(e,'warm-clean'),pick=EP[e]['choices']['trace'],split=EP[e]['choices']['split'],oracle_by_count=ear.index(max(ear)),
        real_earn=[len(state[f'{e}.q{m}']['rules']) for m in range(4)],trace_scores=[round(p['warm']['trace']['scores'][u]['trace'],3) for u in p['menu']],split_scores=[round(p['warm']['trace']['scores'][u]['split'],3) for u in p['menu']])
INFO['menus']=J
# 7
for k,n in(('damage',1),): ck('7 one damaged target',len(lost)==n==len(extra['damage']),lost)
e,i=lost[0]; ed=[tuple(x) for x in panel[i]['edges']]; r=state[f"{e}.q{EP[e]['choices']['trace']}"]['rules']; y=S[i]['answer']; pr=eps[e]['pair']; rd=set(ed); sub={}
for nme,g in(('read',rd),('true links',TE[i]),*(('read minus extra %d'%(k+1),rd-{x}) for k,x in enumerate(sorted(rd-TE[i])))):
    tb,ta=terms(g,Q[i],partial(pr)),terms(g,Q[i],tab(pr,r))
    sub[nme]=dict(right_cost=[tb.get(y),ta.get(y)],others=[sorted(c for w,c in t.items() if w!=y) for t in(tb,ta)],right=[answer(g,Q[i],t)==y for t in(partial(pr),tab(pr,r))])
for j in r: sub['read, only rule %d'%j]=dict(right=answer(rd,Q[i],tab(pr,{j:r[j]}))==y)
dm=extra['damage'][0]; ex=sorted(rd-TE[i])
INFO['damage']=dict(episode=e,role=S[i]['role'],k=S[i]['k'],missing=len(TE[i]-rd),extra=len(ex),extra_is_one_pair_both_ways=len(ex)==2 and ex[0][:2]==ex[1][:2][::-1],extra_touches_question_end=[any(v in Q[i] for v in x[:2]) for x in ex],rules_right=all(v==truth[e]['truth'][j] for j,v in r.items()),variants=sub,also_full_rules=answer(rd,Q[i],T)==y)
ck('7 damage fields',dm['extra']==len(ex) and dm['missing']==len(TE[i]-rd) and dm['right_answer_cost']==sub['read']['right_cost'] and dm['other_answers_cost']==sub['read']['others'] and dm['on_true_links']==sub['true links']['right'] and dm['role']==S[i]['role'] and dm['k']==S[i]['k'],sub)
RD={}
for ro in extra['reading']:
    q=[i for i in S if S[i]['role']==ro]; R={i:{tuple(x) for x in panel[i]['edges']} for i in q}
    RD[ro]=dict(stories=len(q),exact=sum(R[i]==TE[i] for i in q),missing=sum(len(TE[i]-R[i]) for i in q),extra=sum(len(R[i]-TE[i]) for i in q),links=sum(len(TE[i]) for i in q))
cmp(RD,extra['reading'],'7 extra.json reading'); INFO['reading total']={k:sum(v[k] for v in RD.values()) for k in('stories','exact','missing','extra','links')}
fm=sorted((e,S[i]['role'],S[i]['k'],answer(panel[i]['edges'],Q[i],T,True)[1]) for i in G for e in[S[i]['episode']] if S[i]['answer'] and answer(panel[i]['edges'],Q[i],T)!=S[i]['answer'])
ck('7 extra.json full rules miss',fm==sorted((x['episode'],x['role'],x['k'],x['outcome']) for x in extra['full_rules_miss']),fm)
GX={}
for r in rows:
    if r['condition'] not in guardx: continue
    b,a,y=r['before'],r['after'],r['reference']
    for nme,v in(('as run',a),('no overwriting',a if b is None else b),('changed answer withheld',a if b is None or a==b else None)):
        c=GX.setdefault(r['condition'],{}).setdefault(r['arm'],{}).setdefault(nme,dict(net=0,new_wrong=0,answers_changed=0))
        c['net']+=(int(v==y)-int(b==y)) if y else 0; c['new_wrong']+=v is not None and v!=y and(b is None or b==y); c['answers_changed']+=b is not None and a!=b
cmp(GX,guardx,'7 guard-extra')
INFO['guard-extra warm-clean trace']=GX['warm-clean']['trace']; INFO['guard-extra cold-corrupt trace']=GX['cold-corrupt']['trace']
INFO['totals']={c:{a:M['arms'][c][a] for a in('trace','split')} for c in M['arms']}
json.dump(dict(counts=dict(N),mismatches=BAD,info=INFO),open(B+'review/_recount.json','w'),indent=1,default=str)
for k,v in N.items(): print(k,v,'bad',len(BAD.get(k,[])),BAD.get(k,[])[:2])
print(json.dumps(INFO,default=str,indent=0))
