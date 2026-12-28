import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("<WORK>/brain013/review/b.py").read().split("# analysis")[0])
# S and P... S selection only
n=mm=0
for (c,k),reps in runs.items():
    if not c.startswith("S|"): continue
    for p,l in reps.items():
        rep={i:{} for i in ids[k]}; key=lambda i,r:min(((-t,*S[i].h[u]),i,u) for u,(t,_) in r.items()) if r else None
        tab={i:key(i,{u:flat[u] for u in S[i].g}) for i in ids[k]}
        for x in l:
            b=min(v for v in tab.values() if v); n+=1; mm+=b[2]!=x["uid"]
            i=x["story"]; rep[i][S[i].g[x["uid"]]]=x["reply"]; tab[i]=key(i,ranks(S[i],rep[i]))
print("S choices",n,"mism",mm,round(time.time()-T00,1))
X=J("run/extra.json"); m=b=0
for rate in("0","0.05","0.1"):
  for k in(4,8):
    od=sorted(O["W",k],key=lambda u:-flat[u][0])[:25]
    for q in(10,25):
        R=range(1 if rate=="0" else 10); a={f:0 for f in("q1","future","wrong1","pairs")}
        for p in R:
            d=defaultdict(dict)
            for u in od[:q]:
                s=home[u]; d[s.id][s.g[u]]=simulated_reply(s.true[u],story=s.id,claim=u,replica=p,checker="A",rate=float(rate) or 0)
            for i in ids[k]:
                r=row(S[i],d[i]) if i in d else base[i]
                for f in a:a[f]+=r[f]/len(R)
        for f in a: m+=1; b+=abs(a[f]-X[f"TW|{rate} Q{q} {k}"][f])>.0011
        print("TW",rate,k,q,{f:round(v,2) for f,v in a.items()},"T",X[f"T|{rate} Q{q} {k}"]["q1"],"W",X[f"W|{rate} Q{q} {k}"]["q1"])
print("extra",m,"bad",b)
for q in(10,25):
  for k in(4,8):
    x,y=grid["T|0.05",q,k],grid["W|0.05",q,k]; print("T-W differ any rep Q1",q,k,sum(any(x[p].get(i,base[i])["q1"]!=y[p].get(i,base[i])["q1"] for p in x) for i in ids[k]))
for k in(4,8):
    un=[u for u in O["T",k][:25] if not S[home[u].id].alert[u]]; print(k,"unalerted in T25",len(un),"false",sum(not home[u].true[u] for u in un),"in Q0-correct stories",sum(base[home[u].id]["st"][0]=="correct" for u in un),"tiers",Counter(flat[u][0] for u in O["T",k][:25]))
print("wrong first on prio",{(r,k):len({(p,x["uid"]) for p,l in runs["T|"+r,k].items() for x in l if x["rank"]>0 and x["reply"]!=home[x["uid"]].true[x["uid"]]}) for r in("0.05","0.1") for k in(4,8)})
print("sec",round(time.time()-T00,1))
