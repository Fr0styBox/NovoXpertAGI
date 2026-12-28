"""Optional live NT3 adapter. Call after AnchorReader computes best and where.
Uses indexed tensors from the SAME forward on a frozen no-grad CPU request.
Pass only model-observable inputs and intermediate scores. Keep data local.
"""
import math


def capture(*, b, source, target, word_index, slots, flat, where, best, relation,
            person, pointer, mentions, positions, edge, tolerance=1e-4):
    """word_index is the zero-based non-null class index (predicted label minus 1).
    mentions and positions are batch.mention_entities and batch.mention_positions.
    No access to the batch, labels or raw stories is needed.
    """
    if source == target or min(b,source,target,word_index)<0 or slots<1:
        raise ValueError("invalid pair or label")
    if not math.isfinite(tolerance) or not 0 <= tolerance <= 1e-3:
        raise ValueError("invalid tolerance")
    if any(getattr(t,"requires_grad",False) for t in (flat,where,best,relation,person,pointer,edge)):
        raise ValueError("trace in inference mode only")
    i = (b,source,target,word_index)
    winner = int(where[i])
    anchor, slot = divmod(winner, slots)
    top = float(best[i])
    all_slots = flat[b,:,source,target,word_index].tolist()
    ties = [j for j,x in enumerate(all_slots) if x==top]
    if not ties or ties[0] != winner or not math.isfinite(top) or top <= 0 or max(all_slots)!=top:
        raise ValueError("unmatched non-null score")
    roles=[]
    for role,entity in enumerate((source,target)):
        log_total = float(person[b,anchor,entity,slot,role])
        components=[]
        for j in range(mentions.shape[1]):
            if int(mentions[b,j]) != entity:
                continue
            pos = int(positions[b,j])
            if pos<0:
                raise ValueError("invalid mention")
            lp = float(pointer[b,anchor,j,slot,role])
            if not math.isfinite(lp):
                raise ValueError("invalid log pointer")
            item = dict(position=pos,log_probability=lp,share_within_entity=math.exp(lp-log_total))
            if edge is not None:
                item["anchor_to_mention"]=edge[b,:,anchor,pos].tolist()
                item["mention_to_anchor"]=edge[b,:,pos,anchor].tolist()
                if not all(math.isfinite(x) for x in item["anchor_to_mention"]+item["mention_to_anchor"]):
                    raise ValueError("nonfinite edge")
            components.append(item)
        mass = math.fsum(c["share_within_entity"] for c in components)
        if not components or not math.isfinite(log_total) or not math.isclose(
                mass,1.,abs_tol=tolerance,rel_tol=0):
            raise ValueError("mention reconstruction mismatch")
        roles.append(dict(log_probability=log_total,mentions=components))
    local = float(relation[b,anchor,slot,word_index])
    reconstructed = local + roles[0]["log_probability"] + roles[1]["log_probability"]
    if not math.isclose(top,reconstructed,abs_tol=tolerance,rel_tol=0):
        raise ValueError("reader score mismatch")
    return dict(anchor=anchor,slot=slot,tied_positions=[divmod(j,slots) for j in ties],
                relation_score=local,source=roles[0],target=roles[1],score=top,
                score_residual=abs(top-reconstructed),edge_features_recorded=edge is not None)
