"""Private J correction applied after the frozen decoder. Same rule as the panel inference."""
import sys, numpy as np, torch
def predict(model, cr, example, cfg):
    sys.path[:0]=[cfg["kit"]]
    import effect_probe as E
    base=cr.cr
    cap={}
    hook=model.norm.register_forward_hook(lambda m,i,o:cap.__setitem__("h",o.detach()))
    with torch.no_grad(): out=model(cr.collate([example]))
    hook.remove()
    pred,_=cr.decode(out,[example])
    row=pred[0]
    if cfg.get("head") is None or row.get("abstain"): return pred
    U,SE,NULL=[cr.PREDICATES.index("guards_unseen"),cr.PREDICATES.index("guards_seen"),cr.NULL]
    q=np.load(cfg["head"],allow_pickle=False)
    head=dict(mode="joint",params=[q[f"p{i}"] for i in range(5)],means=(q["mx"],q["my"]),scales=(q["sx"],q["sy"]))
    fg=[int(n[1:]) for n in row["spans"]]; pairs=[(a,b) for a in fg for b in fg if a!=b]
    if not pairs: return pred  # fewer than two spans: nothing to score or correct
    sc=base.pair_scores(out,0,torch.tensor([p[0] for p in pairs]),torch.tensor([p[1] for p in pairs]))
    sc=torch.cat([sc,torch.zeros_like(sc[:,:1])],-1)
    pool=lambda a: cap["h"][0][example.spans[a][0]:example.spans[a][1]].mean(0)
    x=torch.stack([pool(a) for a,_ in pairs]).double().numpy(); y=torch.stack([pool(b) for _,b in pairs]).double().numpy()
    d=torch.tensor(E.calibrated_margin(head,x,y,(sc[:,U].double()-sc[:,SE].double()).numpy()),dtype=sc.dtype)
    p=torch.maximum(sc[:,U],sc[:,SE]); m=sc.clone()
    m[:,U]=p+torch.clamp(d,max=0); m[:,SE]=p-torch.clamp(d,min=0)
    rel=[]
    for (a,b),r in zip(pairs,m):
        best=r.topk(2)
        if best.values[0]==best.values[1] or int(best.indices[0])==NULL: continue
        rel.append([f"s{a}",cr.PREDICATES[int(best.indices[0])],f"s{b}"])
    row["relations"]=rel
    return pred
