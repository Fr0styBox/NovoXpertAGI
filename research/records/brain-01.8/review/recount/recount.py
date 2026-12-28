import sys, json, time
T0=time.monotonic()
sys.dont_write_bytecode=True
from collections import defaultdict as dd, Counter
from itertools import product, combinations
from statistics import mean
P="<WORK>/brain018/"
sys.path.insert(0,P+"kit")
from score17 import solve
from readout_tools import anchor_top, triage
sys.path.insert(0,"<WORK>/brain017/run")
from common17 import L
T1=time.monotonic()
J=lambda p:json.load(open(P+p,encoding="utf-8"))
JL=lambda p:[json.loads(x) for x in open(P+p,encoding="utf-8")]
gold=J("sealed/gold.json"); truth=gold["truth"]; gold=gold["stories"]; sealed=J("sealed/answers.json")
items={i["id"]:i for i in J("run/items.json")}; panel={r["id"]:r for r in JL("run/panel.jsonl")}
eps={e["episode"]:e for e in J("run/episodes.json")}; tabs=JL("run/tables.jsonl"); runs=JL("run/runs.jsonl"); hist=JL("run/histories.jsonl")
ptr=JL("run/pointer.jsonl"); pj=J("run/pointer.json"); M=J("run/metrics.json"); dec=J("run/decision.json"); reg=J("run/registry.json"); lock=J("run/locked.json"); out=J("run/outcome.json"); jobs=J("run/jobs.json")
T2=time.monotonic()
OUT={}; DIFF=[]; NCMP=Counter()
def cmp(sec,name,mine,theirs):
    NCMP[sec]+=1
    if mine!=theirs: DIFF.append([sec,name,mine,theirs])
def near(sec,name,a,b,tol=.0011):
    NCMP[sec]+=1
    if b is None or abs(a-b)>tol: DIFF.append([sec,name,round(a,4),b])
W=L.words; voc=dict(words=W,inverse=L.inverse); by={tuple(v):w for w,v in W.items()}
marks={v[1] for v in W.values()}; gv={x for i in items.values() for x in i["genders"].values()}
OUT["marks"]=[sorted(map(str,marks)),sorted(map(str,gv))]
gm={g:(g if g in marks else next(m for m in marks if str(m)[0].lower()==str(g)[0].lower())) for g in gv}
Q,F,E={},{},{}
for u,i in items.items():
    p=i["people"]; Q[u]=tuple(p.index(x) for x in i["question"]); F[u]={n:gm[i["genders"][x]] for n,x in enumerate(p)}
    E[u]=frozenset(map(tuple,panel[u]["edges"]))
kd=lambda k:{a:b for a,b in (x.split("=") for x in k.split(","))} if k else {}
key=lambda d:",".join(f"{j}={d[j]}" for j in sorted(d))
CT={}
def comp(e,k):
    if (e,k) not in CT:
        t=L.table(tuple(eps[e]["pair"]),kd(k))
        CT[e,k]={(a,b):by[t[W[a][0],W[b][0]],W[b][1]] for a in W for b in W if (W[a][0],W[b][0]) in t}
    return CT[e,k]
SC={}
def ans(g,q,e,k):
    z=(g,q,e,k)
    if z not in SC: SC[z]=solve(g,q,comp(e,k))
    return SC[z]
# J: word index from the rows
vote=dd(Counter)
for r in panel.values():
    for (a,b,w),m in zip(r["edges"],r["margins"]):
        s=r["scores"][a][b]; i=max(range(len(s)),key=s.__getitem__); vote[w][i]+=1
ix={w:c.most_common(1)[0][0] for w,c in vote.items()}
OUT["word_index_clean"]=all(len(c)==1 for c in vote.values()) and len(set(ix.values()))==len(ix); OUT["words_indexed"]=len(ix)
def jg(u):
    s=panel[u]["scores"]; f=F[u]; g=set()
    for i,j in combinations(range(len(f)),2):
        best=(0,None)
        for w in ix:
            t,m=W[w]
            if m!=f[j]: continue
            v=by[L.inverse[t],f[i]]
            x=s[i][j][ix[w]]+s[j][i][ix[v]]
            if x>best[0]: best=(x,((i,j,w),(j,i,v)))
        if best[1]: g|=set(best[1])
    return frozenset(g)
sib=[u for u,g in gold.items() if g["role"]=="sibling"]
G={}
for u in sib:
    G[u]=dict(B=anchor_top(panel[u]["edges"],panel[u]["evidence"]),J=jg(u),S=frozenset(map(tuple,panel[u]["sharp"])))
prim=[r for r in runs if r["route"]=="strict" and r["first"]=="rank" and r["second"] is None]
hot={(r["episode"],r["serve"][a]) for r in prim for a in("U","V","R","E","E+","G","N")}
tabs.sort(key=lambda t:(t["episode"],t["rules"]) not in hot)
PR={};TRIG={}; cells=Counter(); bad=Counter(); badrows=[]
stored={(t["case"],t["rules"]):t["by"] for t in tabs}
CMAX=26
full=True
for t in tabs:
    e,u,k=t["episode"],t["case"],t["rules"]
    if time.monotonic()-T0>CMAX and (e,k) not in hot: full=False;break
    q=Q[u]; d=lambda g:ans(frozenset(g),q,e,k)[0]
    a=triage(E[u],F[u],voc,d); b=triage(G[u]["B"],F[u],voc,d)
    m=dict(A=a["original"],B=b["original"],C=a["candidate"],D=b["candidate"],J=d(G[u]["J"]),S=d(G[u]["S"]))
    TRIG[u,k]=a["trigger"]; PR[u,k]=m
    for z,v in m.items():
        cells[z]+=1
        if v!=t["by"][z]: bad[z]+=1; badrows.append([u,k,z,v,t["by"][z]])
    x=ans(E[u],q,e,k)
    if (x[0],x[1],x[2])!=(t["answer"],t["cost"],t["status"]): bad["A detail"]+=1
    if t["hit"]["A"]!=a["trigger"] or t["hit"]["B"]!=b["trigger"]: bad["hit"]+=1
OUT["cells"]=dict(cells);OUT["cells_different"]=dict(bad);OUT["bad_rows"]=badrows[:40];OUT["all_cells"]=full
T3=time.monotonic()
def pr(u,k,z): return PR[u,k][z] if (u,k) in PR else stored[u,k][z]
def grade(u,a):
    r=gold[u]["answer"]
    if r is None: return "accepted" if a else "quiet"
    return "open" if a is None else "right" if a==r else "wrong"
ids=dd(list)
for u in sib: ids[gold[u]["episode"]].append(u)
val=lambda g:(g=="right")-(g in("wrong","accepted"))
grp=lambda r:"clean" if "clean" in r["kinds"] else None if r["grade"]=="right" else r["grade"]
R=dd(list)
for r in prim: R[grp(r)].append(r)
OUT["lessons"]={str(k):len(v) for k,v in R.items()}
for g,n in M["lessons"].items(): cmp("2","lessons "+g,len(R[g]),n)
# 2
tot={}
for g in("clean","mixed","wrong","stress"):
    for a in("U","V","R","E","E+","G","N"):
        for z in "ABDJSC":
            c=Counter(grade(u,pr(u,r["serve"][a],z)) for r in R[g] for u in ids[r["episode"]])
            tot[f"{g}/{a}/{z}"]=dict(c); cmp("2",f"totals {g}/{a}/{z}",dict(c),M["totals"][g][a][z])
OUT["totals"]=tot
# 3
def moves(g,x,y):
    mv=Counter();ca=dd(set);ep=dd(list)
    for r in R[g]:
        n=0
        for u in ids[r["episode"]]:
            a,b=(grade(u,pr(u,r["serve"][s],z)) for z,s in (x,y))
            n+=(b=="right")-(b=="wrong")-(a=="right")+(a=="wrong")
            if a!=b: mv[a+"->"+b]+=1;ca[a+"->"+b].add(u)
        ep[r["episode"]].append(n)
    pp={str(t):mean(mean(ep[e]) for e in eps if eps[e]["twin"]==t and e in ep) for t in range(4) if any(eps[e]["twin"]==t and e in ep for e in eps)}
    ls={k:[v,len(ca[k])] for k,v in mv.items() if k=="right->open" or k in("right->wrong","open->wrong") or k.endswith("->accepted")}
    return dict(mv),{k:sorted(v) for k,v in ca.items()},{e:mean(v) for e,v in ep.items()},pp,ls
OUT["R_vs_V"]={}
for g in("clean","mixed","wrong","stress"):
    for z in "ABD":
        m,c,ep,pp,ls=moves(g,(z,"V"),(z,"R")); s=M["R against V"][g][z]
        OUT["R_vs_V"][g+"/"+z]=dict(moves=m,pairs=pp,cases={k:len(v) for k,v in c.items()})
        cmp("3",f"RvV moves {g}/{z}",m,s["moves"]);cmp("3",f"RvV cases {g}/{z}",c,s["distinct_cases"])
        for n,x,y in(("pairs",pp,s["pairs"]),("episodes",ep,s["episodes"])):
            for i in set(x)|set(y): near("3",f"RvV {n} {g}/{z}/{i}",x.get(i,99),y.get(i))
loss={}
for n,g,x,y in(("D/R against A/R, clean","clean",("A","R"),("D","R")),("D/R against A/R, mixed","mixed",("A","R"),("D","R")),("D/R against D/V, clean","clean",("D","V"),("D","R")),("D/R against D/V, mixed","mixed",("D","V"),("D","R")),("clean D/R against A/U","clean",("A","U"),("D","R"))):
    m,c,_,_,ls=moves(g,x,y); loss[n]=dict(moves=m,losses=ls,cases={k:c[k] for k in ls})
    cmp("3","losskinds "+n,ls,dec["loss_kinds"][n]); cmp("3","losses "+n,sum(v[0] for v in ls.values()),dec["losses"][n])
OUT["losses"]=loss
inf=dd(list)
clean={r["episode"]:r for r in R["clean"]}
for r in R["mixed"]:
    V=r["arms"]["V"]
    if V["status"]!="DISPUTED" and "EXCLUDED" not in V["flags"].values(): continue
    e=r["episode"]; ds=[u for u in ids[e] if pr(u,r["serve"]["V"],"D")!=pr(u,clean[e]["serve"]["U"],"D")] if e in clean else []
    T=truth[e]
    inf[r["twin"]].append(dict(snapshot=r["snapshot"],episode=e,differ=len(ds),U=r["serve"]["U"],V=r["serve"]["V"],R=r["serve"]["R"],truth=T,flags=V["flags"],excluded_is_right=[j for j,f in V["flags"].items() if f=="EXCLUDED" and V["lesson"].get(j)==T[int(j)]]))
OUT["contradicted_mixed"]=inf
cmp("3","informative pairs",sorted(t for t,v in inf.items() if any(x["differ"] for x in v)),dec["informative_pairs"])
pp=OUT["R_vs_V"]["mixed/D"]["pairs"]
cmp("3","pairs gaining",[k for k,v in pp.items() if v>0],dec["pairs_gaining"]);cmp("3","pairs losing",[k for k,v in pp.items() if v<0],dec["pairs_losing"])
cmp("3","reading","inconclusive" if sum(any(x["differ"] for x in v) for v in inf.values())<3 else "?",dec["reading"])
# 4 + gate from receipts
rec={};wh={}
def walk(d):
    if isinstance(d,dict):
        if isinstance(d.get("id"),str) and d.get("receipts"): rec[d["id"]]=d["receipts"]
        if isinstance(d.get("where"),dict): wh.update(d["where"])
        for v in d.values(): walk(v)
    elif isinstance(d,list):
        for v in d: walk(v)
walk(lock)
gc=Counter()
for g in("clean","mixed","wrong","stress"):
    c=Counter()
    for r in R[g]:
        T=truth[r["episode"]]
        for a in("U","R","E","E+","G"):
            for j,v in kd(r["serve"][a]).items(): c[a+(" right" if v==T[int(j)] else " wrong")+" slot"]+=1
    cmp("4","slots "+g,dict(c),M["slots served"][g]); OUT["slots/"+g]=dict(c)
snapgate=[]
for r in prim:
    e=r["episode"]; rs=rec.get(r["snapshot"])
    if not rs: gc["no receipts found"]+=1;continue
    ws=[w for w in product(*eps[e]["domains"]) if all(ans(E[u],Q[u],e,key({str(i):x for i,x in enumerate(w)}))[0]==a for u,a in rs)]
    forced={str(j):ws[0][j] for j in range(2) if ws and len({w[j] for w in ws})==1}
    les=kd(r["serve"]["U"])
    gc["lesson = forced values" if forced==les else "lesson inside forced values" if les.items()<=forced.items() else "lesson NOT forced"]+=1
    gc["receipt families distinct" if len({reg[u] for u,_ in rs})==2 else "receipt families repeated"]+=1
    w=[a!=sealed[u][f"{Q[u][0]},{Q[u][1]}"]["composition"] for u,a in rs]; gc[f"{grp(r)} wrong receipts {sum(w)}"]+=1
    n=sum(v!=truth[e][int(j)] for j,v in les.items()); want="right" if n==0 else "wrong" if n==len(les) else "mixed"
    if r["grade"]!="stress" and want!=r["grade"]: gc["grade differs"]+=1
OUT["gate"]=dict(gc)
# 5
H=dd(lambda:dd(lambda:dd(list)))
snapg={r["snapshot"]:grp(r) for r in prim}; twowrong=0
memo={}
def net(e,k,z):
    if (e,k,z) not in memo: memo[e,k,z]=sum(val(grade(u,pr(u,k,z))) for u in ids[e])
    return memo[e,k,z]
nz=dd(lambda:dd(lambda:dd(list)))
for h in hist:
    g=snapg.get(h["snapshot"])
    if g is None: continue
    s=(g,h["snapshot"]); e=h["episode"]
    if h["name"]=="noise": nz[s][h["first_wrong"],h["second_wrong"]]["x"].append(h);continue
    a,b=h["first_from"],h["second_from"]
    ps=["both true"] if a is None and b is None else ["second false"] if a is None else ["first false"] if b is None else ["both from one false world","any"] if a==b else ["from two false worlds","any"]
    if a is not None and a==b and a in h["built_from"]: ps.append("the false world that built the lesson")
    for p in ps: H[g][h["snapshot"]][p].append(h)
part={}
for g in("clean","mixed","wrong","stress"):
    pv={}
    for a in("R","V","N","E","E+","U","G"):
        for z in "DAJ":
            for p in("both true","first false","second false","both from one false world","from two false worlds","any","the false world that built the lesson"):
                x=sum(mean(net(h["episode"],h["serve"][a],z) for h in d[p]) for d in H[g].values() if d.get(p)); pv[p,a,z]=x
                if p!="any":
                    st=M["checker"][g]["parts"][p].get(z)
                    if st: near("5",f"{g}/{p}/{z}/{a}",x,st[a])
                if z=="D" and g in("clean","mixed"): part[f"{g}/{p}/{a}"]=round(x,3)
            mx=dict(common=.95*pv["both true",a,z]+.05*pv["both from one false world",a,z],independent=.9025*pv["both true",a,z]+.0475*(pv["first false",a,z]+pv["second false",a,z])+.0025*pv["any",a,z])
            alt=mx["independent"]+.0025*(pv["from two false worlds",a,z]-pv["any",a,z])
            for n,v in mx.items():
                near("5",f"{g}/mixture {n}/{z}/{a} (alt without same world {round(alt,3)})",v,M["checker"][g]["5 % per reply"][z][a][n]); 
                if z=="D" and g in("clean","mixed"): part[f"{g}/mix {n}/{a}"]=round(v,3)
    for a in("R","V","N","E","E+"):
        x=0
        for (gg,s),d in nz.items():
            if gg==g:
                for (f1,f2),y in d.items(): x+=(.05 if f1 else .95)*(.05 if f2 else .95)*mean(net(h["episode"],h["serve"][a],"D") for h in y["x"])
        near("5n",f"{g}/random noise/{a}",x,M["checker"][g]["random wrong term, 5 % per reply, readout D"][a],.02)
OUT["checker"]=part
OUT["part_lessons"]={g:{p:sum(1 for d in H[g].values() if d.get(p)) for p in("both true","first false","the false world that built the lesson")} for g in H}
# 6
rc=Counter(); prob=[]; distinctq=dd(set)
sfam={reg[u] for u in sib}
for r in prim:
    if r["snapshot"] not in rec: continue
    base={reg[u] for u,_ in rec[r["snapshot"]]}
    for a,A in r["arms"].items():
        used=set(base); ch={c[0]:c for c in A["challenges"]}
        for z,exp,rep in A["asked"]:
            u,ij=(wh[z][0],wh[z][1:]) if "." in z else (z,Q[z])
            s=sealed[u][f"{ij[0]},{ij[1]}"]; c,t=s["composition"],s["tree"]
            rule=c if c is not None and (not s["in_tree"] or t==c) else None
            rc["asked"]+=1; distinctq[grp(r)].add(z)
            if rep!=rule: rc["reply breaks rule"]+=1;prob.append([r["snapshot"],a,z,rep,s])
            if s["in_tree"] and t==c: rc["agree with tree"]+=1
            elif not s["in_tree"]: rc["composition only"]+=1
            if s["text"] is not None and s["text"]!=c: rc["text differs"]+=1
            if reg[u] in used: rc["family reused"]+=1;prob.append([r["snapshot"],a,z,"family"])
            if reg[u] in sfam or gold[u]["role"]=="sibling": rc["family of a sibling"]+=1
            if gold[u]["episode"]!=r["episode"]: rc["other episode"]+=1
            used.add(reg[u])
            if z in ch and ch[z][1]=="TERM" and ch[z][2]!=rep: rc["challenge differs from reply"]+=1
            if z in ch: rc["mode "+ch[z][1]]+=1
OUT["replies"]=dict(rc);OUT["reply_problems"]=prob[:20];OUT["families"]=[len(reg),len(set(reg.values()))]
# 7
for nm,rows in(("all 45",prim),("42 lessons",[r for r in prim if grp(r)])):
    ks={(r["episode"],r["serve"][a]) for r in rows for a in "UVR"}
    c={True:Counter(),False:Counter()}; st={True:set(),False:set()};n0={True:set(),False:set()}
    for e,k in ks:
        for u in ids[e]:
            t=TRIG[u,k]; g=grade(u,pr(u,k,"A")); c[t][g]+=1; (n0 if gold[u]["answer"] is None else st)[t].add(u)
    OUT["pointer "+nm]={str(t):dict(c[t],stories=len(st[t]),unsupported_stories=len(n0[t])) for t in c}|{"tables":len(ks)}
    if nm=="all 45" or not any(x[0]=="7" and False for x in DIFF):
        for t,s in((True,pj["rate_when_in_doubt"]),(False,pj["rate_otherwise"])):
            n=sum(c[t][x] for x in("right","open","wrong"))
            for x in("right","open","wrong"): cmp("7 "+nm,f"trigger {t} {x}",c[t][x],s[x])
            cmp("7 "+nm,f"trigger {t} stories",len(st[t]),s["stories"]);near("7 "+nm,f"trigger {t} not_right",1-c[t]["right"]/n,s["not_right"],.0001);near("7 "+nm,f"trigger {t} wrong_share",c[t]["wrong"]/n,s["wrong_share"],.0001)
            for x in("accepted","quiet"): cmp("7 "+nm,f"trigger {t} {x}",c[t][x],pj["unsupported"][str(t)].get(x,0))
            cmp("7 "+nm,f"unsupported {t} stories",len(n0[t]),pj["unsupported"][str(t)]["stories"])
        for x in("open","wrong"): cmp("7 "+nm,"share "+x,[c[True][x],c[True][x]+c[False][x]],pj["share_of_errors_in_doubt"][x])
mv=dd(Counter); rowbad=Counter(); chk=0; uns=Counter()
pair=lambda a,b:tuple(sorted((a,b)))
story=dd(lambda:dd(Counter))
for r in ptr:
    u,e,k=r["case"],r["episode"],r["rules"]; q=Q[u]; g=E[u]; ge=frozenset(map(tuple,gold[u]["edges"]))
    fix=lambda ps:frozenset(x for x in g if pair(*x[:2]) not in ps)|frozenset(x for x in ge if pair(*x[:2]) in ps)
    go=lambda h:grade(u,ans(h,q,e,k)[0])
    a0=go(g); dp={pair(*x) for x in r["disputed"]}; n=len(dp); 
    if not TRIG[u,k]: rowbad["row not triggered"]+=1
    if a0!=r["grade"]: rowbad["grade"]+=1
    mg={}
    for x,m in zip(panel[u]["edges"],panel[u]["margins"]): mg[pair(*x[:2])]=min(m,mg.get(pair(*x[:2]),1e9))
    pf=r["proofs"]["A"]["every"] or r["proofs"]["A2"]["every"] or r["proofs"]["A+"]["every"]
    pp={pair(*x[:2]) for x in pf}&set(mg)
    low=lambda S:set(sorted(S,key=lambda p:(mg[p],p))[:n])
    alone=sorted({pair(*x[:2]) for x in g if (x[1],x[0],by[L.inverse[W[x[2]][0]],F[u][x[0]]]) not in g})
    m=dict(disputed=go(fix(dp)),whole_story=go(ge),lowest_margin_on_the_proof=go(fix(low(pp))),lowest_margin_anywhere=go(fix(low(mg))),J=grade(u,pr(u,k,"J")))
    for x,y in m.items():
        if y!=r["reread"][x]: rowbad[x]+=1
    if n!=r["reread"]["checks"]: rowbad["checks"]+=1
    if gold[u]["answer"] is None:
        for x,y in m.items(): uns[x+" "+a0+"->"+y]+=1
        continue
    chk+=n
    for x,y in m.items(): mv[x][a0+"->"+y]+=1; story[x][u][a0+"->"+y]+=1
    for nm,S in(("links_without_partner",alone),("links_on_the_proof",sorted(pp))):
        cs=list(combinations(S,min(n,len(S))))
        if len(cs)>300: cs=cs[:300];rowbad["cut "+nm]+=1
        for z in cs: mv[nm][a0+"->"+go(fix(set(z)))]+=1/len(cs)
nets={}
for x,c in mv.items():
    nets[x]=round(sum(v*(val(k.split("->")[1])-val(k.split("->")[0])) for k,v in c.items()),3)
    near("7",f"net {x}",nets[x],pj["reread"][x]["net"],.0021)
    for k in set(c)|set(pj["reread"][x]["moves"]): near("7",f"moves {x} {k}",c[k],pj["reread"][x]["moves"].get(k,0),.0011)
cmp("7","rows",len(ptr),107)
OUT["reread_nets"]=nets;OUT["reread_row_differences"]=dict(rowbad);OUT["reread_unsupported"]=dict(uns);OUT["checks_supported"]=chk;OUT["checks_all"]=sum(r["reread"]["checks"] for r in ptr);OUT["pointer_distinct_stories"]=len(story["disputed"])
OUT["reread_right_to_open_stories"]={u:dict(c) for u,c in story["disputed"].items() if any(k.startswith("right->") and k!="right->right" for k in c)}
OUT["reread_same_result_proof_vs_disputed"]=sum(r["reread"]["disputed"]==r["reread"]["lowest_margin_on_the_proof"] for r in ptr)
# 8
pk={(r["episode"],r["snapshot"]):r for r in prim}; dc=Counter(); gains=[]
aw=out["ask_withdrawn"]["jobs"]
for jk in jobs:
    e,s,arm=jk.split("."); r=pk[e,s]
    for ph in("ask","ask_again","ask_control","ask_withdrawn"):
        x=out[ph]["jobs"][jk]
        for z in "AD":
            for u,v in x["experimental"][z].items():
                dc[ph+" cells"]+=1
                if v!=(pr(u,r["serve"]["V" if ph=="ask_withdrawn" else arm],z)): dc[ph+" differs"+(" from V" if ph=="ask_withdrawn" else "")]+=1
    if arm!="R" or grp(r)!="mixed": continue
    vk=f"{e}.{s}.V"
    for u,v in out["ask"]["jobs"][jk]["experimental"]["D"].items():
        if grade(u,v)=="right" and grade(u,out["ask"]["jobs"][vk]["experimental"]["D"][u])!="right":
            ds=kd(r["serve"]["R"]); rep=[j for j,x in ds.items() if kd(r["serve"]["U"]).get(j)!=x==truth[e][int(j)] and grade(u,pr(u,key({a:b for a,b in ds.items() if a!=j}),"D"))!="right"]
            if rep: gains.append(dict(episode=e,twin=r["twin"],snapshot=s,case=u,repaired=rep,gone_after_withdrawal=grade(u,aw[jk]["experimental"]["D"][u])!="right",already_right_under_U=grade(u,pr(u,r["serve"]["U"],"D"))=="right"))
OUT["disk"]=dict(dc);OUT["gains"]=gains
cmp("8","records",len(gains),dec["changed_rule_gains_on_disk"]["records"]);cmp("8","cases",len({g["case"] for g in gains}),dec["changed_rule_gains_on_disk"]["distinct_cases"]);cmp("8","gone",sum(g["gone_after_withdrawal"] for g in gains),dec["changed_rule_gains_on_disk"]["gone_after_withdrawal"])
cmp("8","gain list",sorted((g["snapshot"],g["case"]) for g in gains),sorted((g["snapshot"],g["case"]) for g in dec["gains"]))
OUT["compared"]=dict(NCMP);OUT["differences"]=DIFF;OUT["seconds"]=dict(imports=T1-T0,load=T2-T1,tables=T3-T2,total=time.monotonic()-T0)
json.dump(OUT,open(P+"review/recount.json","w",encoding="utf-8",newline="\n"),indent=1,sort_keys=True,default=str)
show={k:v for k,v in OUT.items() if k not in("totals","differences","bad_rows")}
print(json.dumps(show,default=str));print(len(DIFF));[print(json.dumps(x,default=str)[:420]) for x in DIFF[:45]]
print("BAD",OUT["bad_rows"][:8])
