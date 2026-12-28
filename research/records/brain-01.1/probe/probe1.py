"""Development probe, NON-scored inputs only (seeds 990001/990002, never used by any frozen panel).
Read-only on everything outside this folder. Prints aggregates only, never story text."""
import ast, csv, json, os, random, sys, time
sys.dont_write_bytecode = True
T0 = time.time()
CFG = json.load(open("<WORK>/opt06/ergt-home-v3/config.json"))
os.environ["ERGT_HOME"] = CFG["ergt_home"]
sys.path.insert(0, CFG["library"] + "/src")
sys.path.insert(0, "<WORK>/brain01/kit/reference")
import torch
torch.set_num_threads(2)
from ergt.nt3 import data, kinship, generator as G
from ergt.nt3.reader import NT3Reader, make_story
from geometry_contract import shift
NT3 = "<NT3_HOME>/data/nt3/"
csv.field_size_limit(10**9)
reader = NT3Reader.from_checkpoint(CFG["checkpoints"]["kinship_text"]["path"])
m = reader.model
print("model", reader.name, type(m.reader).__name__, "kernel", m.substrate.kernel, "worlds", m.substrate.config.n_worlds,
      "steps", m.substrate.config.field_steps, "load s", round(time.time() - T0, 1), flush=True)
pools = json.load(open(NT3 + "template_pools.json", encoding="utf-8"))["test"]
names = json.load(open(NT3 + "names.json", encoding="utf-8"))
KW = {w for w in kinship.WORDS if "-" not in w}
cap = {}
m.reader.pointer.register_forward_hook(lambda mod, i, o: cap.__setitem__("ptr", o))
m.reader.relation.register_forward_hook(lambda mod, i, o: cap.__setitem__("rel", o))
S = m.reader.slots


def make(seed, n, pool):
    g, rows = G.Generator(pool, names, reader.rules, random.Random(seed)), []
    while len(rows) < n:
        r = g.story(4, "probe", len(rows), "distractors")
        if r:
            rows.append(r)
    return rows


def prep(row, sid):
    people, genders = zip(*(x.split(":") for x in row["genders"].split(",")))
    gold = {}
    stated = list(zip(ast.literal_eval(row["story_edges"]), ast.literal_eval(row["edge_types"])))
    for (a, b), w in stated:
        gold[a, b] = kinship.normalise(w)
    for (a, b), w in stated:
        gold.setdefault((b, a), kinship.inverse_word(kinship.normalise(w), genders[a]))
    h, t = ast.literal_eval(row["query_edge"])
    story = make_story(row["story"], dict(zip(people, genders)), (people[h], people[t]), sid)
    return story, gold, row["target_text"]


def run(story, state=None, W=None):
    """returns dict: table, events [(a,b,kind,t,slot)], logp [T,M,S,2], person [T,E,S,2], answer"""
    batch = data.collate([story], reader.vocabulary)
    if state is None:
        state = m.substrate(batch.token_ids, batch.valid, identity_fibre=batch.fibre)
    W = state["world_edge_weight"] if W is None else W
    logits, where = m.reader(state["psi"], batch, W, return_anchors=True)
    T, M = batch.token_ids.size(1), batch.mention_positions.size(1)
    logp = torch.log_softmax(cap["ptr"].view(1, T, M, S, 2), dim=2)[0]
    rel = cap["rel"].view(1, T, S, -1)[0]
    E = len(story.names)
    ent = torch.tensor(story.mention_entities)
    person = torch.stack([torch.logsumexp(logp[:, ent == e], dim=1) for e in range(E)], dim=1)  # [T,E,S,2]
    table = logits[0, :E, :E].argmax(-1)
    events, edges = [], []
    for a in range(E):
        for b in range(E):
            k = int(table[a, b])
            if a == b or not k:
                continue
            t = int(where[0, a, b, k - 1])
            s = int((rel[t, :, k - 1] + person[t, a, :, 0] + person[t, b, :, 1]).argmax())
            events.append((a, b, k, t, s))
            edges.append((a, b, kinship.WORDS[k - 1]))
    solved = kinship.solve(edges, story.query[0], story.query[1], reader.rules)
    return dict(batch=batch, state=state, W=W, table=table, events=events, logp=logp, person=person, ent=ent,
                answer=solved["answer"], status=solved["status"], logits=logits[0, :E, :E])


def logit(w):
    return torch.log(w) - torch.log1p(-w)


def q(xs, ps=(.05, .25, .5, .75, .95)):
    if not xs:
        return None
    xs = sorted(xs)
    return [round(xs[min(len(xs) - 1, int(p * len(xs)))], 4) for p in ps]


# ---------- A. does psi depend on the edge weights? (identity kernel)
row = make(990001, 1, pools)[0]
story, gold, target = prep(row, "probe-a")
with torch.inference_mode():
    b = data.collate([story], reader.vocabulary)
    s1 = m.substrate(b.token_ids, b.valid, identity_fibre=b.fibre)
    s2 = m.substrate(b.token_ids, b.valid, identity_fibre=b.fibre, intervention="random_geometry", intervention_seed=5)
print("A psi identical under random geometry:", bool((s1["psi"] == s2["psi"]).all()),
      "| edge weights differ:", bool((s1["world_edge_weight"] != s2["world_edge_weight"]).any()))
W = s1["world_edge_weight"]
print("A weight exact zeros share", round(float((W == 0).float().mean()), 4), "exact ones", round(float((W == 1).float().mean()), 6),
      "T", W.size(-1), "per-world median", [round(float(W[0, w][W[0, w] > 0].median()), 3) for w in range(W.size(1))])

# ---------- B. sensitivity to a bounded 0.20 log-odds move
rowsN = make(990001, 240, pools)
stats = dict(events=0, margin=[], d_single=[], d_pair32=[], d_all=[], flip_pair32=0, flip_all=0, ans_pair32=0, ans_all=0,
             lin_all=[], stories=0, wrong_events=0, need=[], fix_all=0, wrong_tried=0)
tB = time.time()
for i, row in enumerate(rowsN[:70]):
    story, gold, target = prep(row, f"probe-n-{i}")
    with torch.no_grad():
        base = run(story)
    stats["stories"] += 1
    W0, pos = base["W"], base["batch"].mention_positions[0]
    free = (W0 > 0) & (W0 < 1)
    for (a, b, k, t, s) in base["events"]:
        for role, own in ((0, a), (1, b)):
            pr = base["person"][t, :, s, role].clone()
            mine = float(pr[own]); pr[own] = -1e9
            rival = int(pr.argmax())
            stats["events"] += 1
            stats["margin"].append(mine - float(pr[rival]))
            L = logit(W0.clamp(1e-12, 1 - 1e-7)).detach().requires_grad_()
            with torch.enable_grad():
                Wp = torch.where(free, torch.sigmoid(L), W0)
                r = run(story, base["state"], Wp)
                J = r["person"][t, rival, s, role] - r["person"][t, own, s, role]
                g, = torch.autograd.grad(J, L)
            g = g * free
            mask_all = torch.zeros_like(g, dtype=torch.bool)
            mask_all[0, :, t, pos] = True; mask_all[0, :, pos, t] = True
            m_own = pos[base["ent"] == own][base["logp"][t, base["ent"] == own, s, role].argmax()]
            m_riv = pos[base["ent"] == rival][base["logp"][t, base["ent"] == rival, s, role].argmax()]
            mask_pair = torch.zeros_like(mask_all)
            for mm in (m_own, m_riv):
                mask_pair[0, :, t, mm] = True; mask_pair[0, :, mm, t] = True
            stats["d_single"].append(0.2 * float((g * mask_all).abs().max()))
            stats["lin_all"].append(0.2 * float((g * mask_all).abs().sum()))
            for name, mk in (("pair32", mask_pair), ("all", mask_all)):
                with torch.no_grad():
                    W2 = torch.where(free & mk, torch.sigmoid(L.detach() + 0.2 * torch.sign(g)), W0)
                    r2 = run(story, base["state"], W2)
                    d = float(r2["person"][t, rival, s, role] - r2["person"][t, own, s, role]) + stats["margin"][-1]
                stats["d_" + name].append(d)
                stats["flip_" + name] += int(not torch.equal(r2["table"], base["table"]))
                stats["ans_" + name] += int((r2["answer"], r2["status"]) != (base["answer"], base["status"]))
    if time.time() - tB > 75:
        break
print("B stories", stats["stories"], "event-roles", stats["events"], "s", round(time.time() - tB, 1))
print("B entity-level pointer margin (log-prob, own minus best rival) q05..q95", q(stats["margin"]), "min", round(min(stats["margin"]), 4))
print("B best single cell 0.20 move, first-order |d margin| q05..q95", q(stats["d_single"]), "max", round(max(stats["d_single"]), 4))
print("B adversarial 32 cells (own+rival mention, 8 worlds, 2 dirs) actual d margin", q(stats["d_pair32"]), "max", round(max(stats["d_pair32"]), 4))
print("B adversarial ALL anchor-mention cells actual d margin", q(stats["d_all"]), "max", round(max(stats["d_all"]), 4), "first-order", q(stats["lin_all"]))
print("B share margin < achievable: single", round(sum(d > mg for d, mg in zip(stats["d_single"], stats["margin"])) / stats["events"], 4),
      "pair32", round(sum(d > mg for d, mg in zip(stats["d_pair32"], stats["margin"])) / stats["events"], 4),
      "all", round(sum(d > mg for d, mg in zip(stats["d_all"], stats["margin"])) / stats["events"], 4))
print("B relation table changed: pair32", stats["flip_pair32"], "all", stats["flip_all"], "| answer/status changed: pair32", stats["ans_pair32"], "all", stats["ans_all"], "of", stats["events"])
json.dump({k: v for k, v in stats.items()}, open("<WORK>/brain01/probe/probe1_B.json", "w"))
print("total s", round(time.time() - T0, 1))
