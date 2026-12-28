import os,sys,json,copy,argparse
from pathlib import Path
from collections import Counter,defaultdict
J=Path(__file__).parent; X=Path(r"<WORK>\review01\xr"); sys.path[:0]=[str(J/"kit"),str(X)]
import numpy as np, torch, torch.nn.functional as F
import codereader2 as c2, score3, xr_control
import effect_probe as E
from compare import compare
torch.set_num_threads(2); torch.set_num_interop_threads(1)
cr=c2.cr; U,SE,NULL=cr.PREDICATES.index("guards_unseen"),cr.PREDICATES.index("guards_seen"),cr.NULL
L=lambda p:[json.loads(l) for l in p.open(encoding="utf-8")]
def W(p,rows): p.write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf-8")
ARMS=("F","T","T_unconstrained","A","J")
SENSE={"nin":1,"not_in":1,"in":0,"not_nin":0}

def load(s):
    b=torch.load(X/f"job/runs/fit-diverse-A1-{s}/reader.pt",map_location="cpu",weights_only=True)
    assert list(b["vocab"])==c2.VOCAB
    m=c2.CodeReader2(b["kernel"],b["use_edges"]); m.load_state_dict(b["state_dict"],strict=True); m.eval(); return m

def forward(model,rows):
    """Per chunk of 4: examples, outputs, h (after norm), g (pre-output type state)."""
    cap={}
    a=model.norm.register_forward_hook(lambda m,i,o:cap.__setitem__("h",o.detach()))
    b=model.type_head[2].register_forward_hook(lambda m,i,o:cap.__setitem__("g",o.detach()))
    for k in range(0,len(rows),4):
        ex=[c2.prepare(r["id"],r["code"]) for r in rows[k:k+4]]
        batch=c2.collate(ex)
        with torch.no_grad(): o=model(batch)
        yield ex,batch,o,cap["h"],cap["g"]
    a.remove(); b.remove()

def pooled(h,e,a): 
    s,t=e.spans[a][0],e.spans[a][1]; return h[s:t].mean(0)

def scores(o,b,pairs):
    a=torch.tensor([p[0] for p in pairs]); d=torch.tensor([p[1] for p in pairs])
    out=[cr.pair_scores(o,b,a[k:k+64],d[k:k+64]) for k in range(0,len(pairs),64)]
    s=torch.cat(out); return torch.cat([s,torch.zeros_like(s[:,:1])],-1)

def winner(row):
    best=row.topk(2)
    return None if best.values[0]==best.values[1] else int(best.indices[0])

def train_cache(model,s):
    rows=sorted(L(X/"job/data/diverse/train-inputs.jsonl"),key=lambda r:r["id"])
    tg={t["id"]:t for t in L(X/"job/data/diverse/train-targets.jsonl")}
    xs,ys,us,vs,zs,meta,G,P,other=[],[],[],[],[],[],[],[],Counter()
    for ex,batch,o,h,g in forward(model,rows):
        for i,e in enumerate(ex):
            t=tg[e.uid]; _,pairs=c2.targets_for(e,t); sc=scores(o,i,pairs)
            eff=[]
            for j,(a,d,lab) in enumerate(pairs):
                if lab in (U,SE): eff.append((a,d,lab,j))
                elif lab!=NULL: other["n"]+=1; other["correct"]+=winner(sc[j])==lab
                else: other["null_n"]+=1; other["null_correct"]+=winner(sc[j])==NULL
            assert len(eff)==2
            ins=t["spans"]; node={(v[1],v[2]):v[0] for v in ins.values()}
            eff.sort(key=lambda z:node[(e.spans[z[1]][2],e.spans[z[1]][3])]!="insert_key")
            n=len(e.ids); G.append(g[i,:n].reshape(n*c2.SLOTS,-1).clone())
            pp=[]
            for a,d,lab,j in eff:
                tgt=node[(e.spans[d][2],e.spans[d][3])]
                xs.append(pooled(h[i],e,a)); ys.append(pooled(h[i],e,d)); us.append(float(sc[j,U])); vs.append(float(sc[j,SE])); zs.append(int(lab==U))
                branch="continue" if any(l.strip()=="continue" for l in e_code[e.uid].splitlines()) else "direct"
                meta.append(dict(id=e.uid,target=tgt,form=t["gate"],a=SENSE[t["gate"]],b=int(branch=="direct")))
                pp.append((o["log_src"][i][:n,:,a]+o["log_dst"][i][:n,:,d]).reshape(-1).clone())
            P.append(torch.stack(pp,-1))
    x,y=torch.stack(xs).double().numpy(),torch.stack(ys).double().numpy()
    u,v,z=np.array(us),np.array(vs),np.array(zs,float)
    bins=Counter((m["form"],m["b"],m["target"]) for m in meta)
    assert len(bins)==16 and set(bins.values())=={48}
    assert all((int(m["a"]==m["b"])==int(zz)) for m,zz in zip(meta,z))
    np.savez(J/f"out/train-{s}.npz",x=x,y=y,u=u,v=v,z=z)
    return rows,x,y,u,v,z,meta,G,P,dict(other)

def detail(d,z,meta,idx):
    t=E.tally(d[idx],z[idx])
    pred=np.sign(d); want=2*z-1
    t["unseen_read_as_seen"]=int(sum((pred[i]<0 and want[i]>0) for i in idx)); t["seen_read_as_unseen"]=int(sum((pred[i]>0 and want[i]<0) for i in idx))
    cells=Counter()
    for i in idx:
        if pred[i]!=want[i]: cells[f"a{meta[i]['a']}b{meta[i]['b']}"]+=1
    t["errors_per_cell"]=dict(cells); return t

def by_target(d,z,meta):
    out={k:detail(d,z,meta,[i for i,m in enumerate(meta) if k=="all" or m["target"]==k]) for k in ("all","insert_key","append_record")}
    rows=defaultdict(list)
    for i,m in enumerate(meta): rows[m["id"]].append(bool(d[i]*(2*z[i]-1)>0))
    out["rows_both_links_correct"]=f"{sum(all(v) for v in rows.values())}/{len(rows)}"
    return out

def fit_T(model,G,P,z,meta):
    n=len(G); K=max(g.shape[0] for g in G)
    GG=torch.zeros(n,K,G[0].shape[1]); PP=torch.full((n,K,2),-1e30)
    for i,(g,p) in enumerate(zip(G,P)): GG[i,:len(g)]=g; PP[i,:len(p)]=p
    head=model.type_head[3]
    Wt=head.weight[[U,SE]].detach().clone().requires_grad_(); bt=head.bias[[U,SE]].detach().clone().requires_grad_()
    opt=torch.optim.Adam([Wt,bt],lr=0.01,weight_decay=0.0); zt=torch.tensor(z,dtype=torch.float32); log={}
    for step in range(321):
        t=GG@Wt.T+bt                                   # [rows,K,2 relations]
        s=(t[:,:,None,:]+PP[:,:,:,None]).amax(1)       # [rows,2 links,2 relations]
        d=(s[...,0]-s[...,1]).reshape(-1)
        if step==0: s0=s.detach().reshape(-1,2).clone()
        loss=F.binary_cross_entropy_with_logits(d,zt)
        if step in (0,32,128,320):
            dn=d.detach().numpy().astype(float)
            log[step]={k:E.tally(dn[[i for i,m in enumerate(meta) if k=="all" or m["target"]==k]],z[[i for i,m in enumerate(meta) if k=="all" or m["target"]==k]])["bce"] for k in ("all","insert_key","append_record")}
        if step==320: break
        opt.zero_grad(); loss.backward(); opt.step()
    return Wt.detach(),bt.detach(),d.detach().numpy().astype(float),s0,log

def fit_residual(x,y,u,v,z,meta,s):
    """compare() once; record per-target BCE at the fixed updates without a second fit."""
    orig=E._response; calls=Counter(); logs=defaultdict(dict)
    def spy(p,xx,yy,mode,truth=None,fixed=None):
        out=orig(p,xx,yy,mode,truth,fixed)
        if truth is not None:
            t=calls[mode]; calls[mode]+=1
            if t in (0,32,128,320):
                d=fixed+orig(p,xx,yy,mode)
                logs[mode][t]={k:E.tally(d[[i for i,m in enumerate(meta) if k=="all" or m["target"]==k]],truth[[i for i,m in enumerate(meta) if k=="all" or m["target"]==k]])["bce"] for k in ("all","insert_key","append_record")}
        return out
    E._response=spy
    try: rep,models=compare(x,y,u,v,z,s)
    finally: E._response=orig
    return rep,models,logs

def margins(name,model_res,x,y,u,v):
    return E.calibrated_margin(model_res[name],x,y,u-v)

def new_rows(arm,sc,o_T,b,pairs,e,h,models):
    """Return the pair score matrix for one arm, from the frozen matrix sc."""
    if arm=="F": return sc
    out=sc.clone()
    if arm.startswith("T"):
        t=scores(o_T,b,pairs)
        keep=[r for r in range(sc.shape[1]) if r not in (U,SE)]
        assert torch.equal(t[:,keep],sc[:,keep])
        if arm=="T_unconstrained": return t
        d=t[:,U]-t[:,SE]
    else:
        x=torch.stack([pooled(h,e,a) for a,_ in pairs]).double().numpy(); y=torch.stack([pooled(h,e,c) for _,c in pairs]).double().numpy()
        r=(sc[:,U].double()-sc[:,SE].double()).numpy()
        d=torch.tensor(E.calibrated_margin(models["add" if arm=="A" else "joint"],x,y,r),dtype=sc.dtype)
    p=torch.maximum(sc[:,U],sc[:,SE])
    out[:,U]=p+torch.clamp(d,max=0); out[:,SE]=p-torch.clamp(d,min=0)
    assert torch.isfinite(out).all() and torch.equal(torch.maximum(out[:,U],out[:,SE]),p)
    return out

def decode_arms(model,model_T,models,rows):
    preds={a:[] for a in ARMS}; stats={a:Counter() for a in ARMS}
    it_T=forward_plain(model_T,rows)
    for (ex,batch,o,h,_),o_T in zip(forward(model,rows),it_T):
        base,_raw=cr.decode(o,ex)
        for i,(e,bp) in enumerate(zip(ex,base)):
            if bp.get("abstain"):
                for a in ARMS: preds[a].append(bp)
                continue
            fg=[int(n[1:]) for n in bp["spans"]]; pairs=[(p,q) for p in fg for q in fg if p!=q]
            sc=scores(o,i,pairs) if pairs else None
            for arm in ARMS:
                rel=[]
                if pairs:
                    m=new_rows(arm,sc,o_T,i,pairs,e,h[i],models)
                    for (p,q),r0,r1 in zip(pairs,sc,m):
                        w0,w1=winner(r0),winner(r1)
                        if arm!="F":
                            guard0=w0 in (U,SE); guard1=w1 in (U,SE)
                            stats[arm]["non_guard_decisions_changed"]+=(not guard0) and w1!=w0
                            stats[arm]["guard_decisions_changed"]+=guard0 and w1!=w0
                            stats[arm]["guard_ties"]+=bool(r1[U]==r1[SE] and r1[U]>=r1.max())
                        if w1 is not None and w1!=NULL: rel.append([f"s{p}",cr.PREDICATES[w1],f"s{q}"])
                if arm=="F": assert rel==bp["relations"]
                preds[arm].append(dict(id=e.uid,spans=bp["spans"],relations=rel))
    return preds,stats

def forward_plain(model,rows):
    for k in range(0,len(rows),4):
        ex=[c2.prepare(r["id"],r["code"]) for r in rows[k:k+4]]
        with torch.no_grad(): yield model(c2.collate(ex))

def export(p):
    sp=p.get("spans",{}); rel=p.get("relations",[]); of=lambda k:[n for n,v in sp.items() if v[0]==k]
    c,i,a=of("condition"),of("insert_key"),of("append_record"); links={}
    for tgt,name in ((i,"insert"),(a,"append")):
        got=[r for s,r,d in rel if len(c)==1 and len(tgt)==1 and s==c[0] and d==tgt[0] and r.startswith("guards")]
        links[name]=got[0] if len(got)==1 else None
    eff={"guards_unseen":"keep_unseen","guards_seen":"keep_seen"}.get(links["insert"]) if links["insert"]==links["append"] else None
    return dict(id=p["id"],condition=sp[c[0]][1:] if len(c)==1 else None,effect=eff),links

def main(s):
    global e_code
    model=load(s)
    e_code={r["id"]:r["code"] for r in L(X/"job/data/diverse/train-inputs.jsonl")}
    rows,x,y,u,v,z,meta,G,P,other=train_cache(model,s)
    r=u-v
    pre=dict(baseline=by_target(r,z,meta),other_positive=f"{other['correct']}/{other['n']}",null_links=f"{other['null_correct']}/{other['null_n']}",
             collisions=E.collisions(x,y,r,z))
    panel=L(J/"panel/inputs.jsonl")
    old=L(J/f"panel/predictions-{s}.jsonl")
    got=[]
    for ex,batch,o,h,g in forward(model,panel): got+=[export(p)[0] for p in cr.decode(o,ex)[0]]
    pre["panel_baseline_reproduced"]=got==old
    (J/f"out/pre-{s}.json").write_text(json.dumps(pre,indent=1))
    print("PRE",s,json.dumps({k:pre[k] for k in ("other_positive","null_links","collisions","panel_baseline_reproduced")}),pre["baseline"]["all"]["correct"],flush=True)
    assert got==old and pre["collisions"]["pooled_plus_margin"]["unavoidable_errors"]==0
    Wt,bt,dT,s0,logT=fit_T(model,G,P,z,meta)
    assert float(np.abs(s0.numpy()-np.stack([u,v],1)).max())<1e-4
    model_T=copy.deepcopy(model)
    with torch.no_grad(): model_T.type_head[3].weight[[U,SE]]=Wt; model_T.type_head[3].bias[[U,SE]]=bt
    rep,models,logs=fit_residual(x,y,u,v,z,meta,s)
    fit={"T":dict(train=by_target(dT,z,meta),n_params=int(Wt.numel()+bt.numel()),bce_at_update=logT)}
    for arm,name in (("A","add"),("J","joint")):
        fit[arm]=dict(train=by_target(margins(name,models,x,y,u,v),z,meta),n_params=models[name]["n_params"],bce_at_update=logs[name])
    (J/f"out/fit-{s}.json").write_text(json.dumps(fit,indent=1))
    torch.save(dict(type_rows=Wt,type_bias=bt),J/f"out/T-{s}.pt")
    for name,m in models.items():
        np.savez(J/f"out/{name}-{s}.npz",**{f"p{i}":p for i,p in enumerate(m["params"])},mx=m["means"][0],my=m["means"][1],sx=m["scales"][0],sy=m["scales"][1])
    for part,data in (("panel",panel),("train",rows)):
        preds,stats=decode_arms(model,model_T,models,data)
        for a in ARMS: W(J/f"out/{part}-{a}-{s}.jsonl",preds[a])
        (J/f"out/{part}-stats-{s}.json").write_text(json.dumps(stats,indent=1))
    print("FIT",s,{a:fit[a]["train"]["all"]["correct"] for a in fit},flush=True)

def score(s):
    cases=L(J/"panel/inputs.jsonl"); code={c["id"]:c["code"] for c in cases}
    gold={g["id"]:g for g in L(J/"panel/evaluator_only.jsonl")}
    tr=L(X/"job/data/diverse/train-inputs.jsonl"); trA={tuple(c2.abstract(r["code"])[0]) for r in tr}
    over={i for i,c in code.items() if tuple(c2.abstract(c)[0]) in trA}
    tg={t["id"]:t for t in L(X/"job/data/diverse/train-targets.jsonl")}; tcode={r["id"]:r["code"] for r in tr}
    out={"overlap_rows":len(over),"arms":{}}
    for arm in ARMS:
        preds=L(J/f"out/panel-{arm}-{s}.jsonl"); ex=[export(p) for p in preds]
        W(J/f"out/panel-export-{arm}-{s}.jsonl",[a for a,_ in ex])
        sc=xr_control.score(J/f"out/panel-export-{arm}-{s}.jsonl")
        links=Counter(); sub={"overlap":Counter(),"other":Counter()}
        for (p,lk) in ex:
            g=gold[p["id"]]; want="guards_unseen" if g["effect"]=="keep_unseen" else "guards_seen"; cond=p["condition"]==g["condition"]
            for n in ("insert","append"): links[n+"_correct"]+=cond and lk[n]==want; links[n+"_missing"]+=lk[n] is None
            links["both_correct"]+=cond and lk["insert"]==lk["append"]==want
            links["insert_append_disagree"]+=bool(lk["insert"] and lk["append"] and lk["insert"]!=lk["append"])
            k="overlap" if p["id"] in over else "other"; sub[k]["n"]+=1; sub[k]["both_correct"]+=cond and p["effect"]==g["effect"]
        train=Counter()
        for p in L(J/f"out/train-{arm}-{s}.jsonl"):
            t=tg[p["id"]]; want=score3.canon(t); got=score3.canon(p); train["n"]+=1; train["exact_graph"]+=got==want
            rule,why=score3.interpret(p,tcode[p["id"]]); sim=rule is not None and all(score3.simulate(rule,c["rows"])==c["kept"] for c in t["checks"])
            train["rule_passes_behaviour_checks"]+=sim; train["rule_produced_but_wrong"]+=rule is not None and not sim
            if got: 
                train["missing_relations"]+=len(want[1]-got[1]); train["extra_relations"]+=len(got[1]-want[1])
        out["arms"][arm]=dict(panel=sc,panel_links=links,panel_by_overlap=sub,train_graphs=train,
            panel_decision_changes=json.loads((J/f"out/panel-stats-{s}.json").read_text()).get(arm,{}),
            train_decision_changes=json.loads((J/f"out/train-stats-{s}.json").read_text()).get(arm,{}))
    # oracle-endpoint probe, separate from the predictions above
    model=load(s); T=torch.load(J/f"out/T-{s}.pt",weights_only=True); model_T=copy.deepcopy(model)
    with torch.no_grad(): model_T.type_head[3].weight[[U,SE]]=T["type_rows"]; model_T.type_head[3].bias[[U,SE]]=T["type_bias"]
    models={}
    for name in ("add","joint"):
        with np.load(J/f"out/{name}-{s}.npz") as q:
            models[name]=dict(mode=name,params=[q[f"p{i}"] for i in range(5)],means=(q["mx"],q["my"]),scales=(q["sx"],q["sy"]))
    orc={a:Counter() for a in ARMS}
    for (ex,batch,o,h,_),o_T in zip(forward(model,cases),forward_plain(model_T,cases)):
        for i,e in enumerate(ex):
            g=gold[e.uid]; c=code[e.uid]; idx={(sp[2],sp[3]):a for a,sp in enumerate(e.spans)}
            ends=[idx[(c.index(t),c.index(t)+len(t))] for t in ("seen.add(k)","out.append(row)")]
            pairs=[(idx[tuple(g["condition"])],d) for d in ends]; sc=scores(o,i,pairs)
            for arm in ARMS:
                m=new_rows(arm,sc,o_T,i,pairs,e,h[i],models); d=m[:,U]-m[:,SE]
                ok=[bool(v>0) if g["effect"]=="keep_unseen" else bool(v<0) for v in d]
                orc[arm]["links_correct"]+=sum(ok); orc[arm]["rows_both_correct"]+=all(ok); orc[arm]["links_n"]+=2
    out["oracle_endpoint_probe"]=orc
    (J/f"out/score-{s}.json").write_text(json.dumps(out,indent=1))
    for a in ARMS:
        v=out["arms"][a]; print(s,a,v["panel"]["counts"]["both_exact"],v["panel"]["counts"]["quartets_both_exact"],dict(v["panel_links"]),dict(v["panel_by_overlap"]["other"]),dict(v["train_graphs"]),orc[a]["links_correct"])

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("action",choices=("fit","score")); p.add_argument("seed",type=int); a=p.parse_args()
    (main if a.action=="fit" else score)(a.seed)
