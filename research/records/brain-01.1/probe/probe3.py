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


from collections import Counter
SENT = {".", "!", "?"}
T1 = time.time()
rows = make(990001, 240, pools)
cat, mg_ok, mg_bad, gapptr, wd = Counter(), [], [], [], torch.zeros(8, 2)
nev = 0
for i, row in enumerate(rows):
    story, gold, target = prep(row, f"probe-n-{i}")
    with torch.no_grad():
        r = run(story)
    E, toks = len(story.names), story.tokens
    lg = r["logits"]
    pred = {(a, b): kinship.WORDS[int(r["table"][a, b]) - 1] for a in range(E) for b in range(E) if a != b and int(r["table"][a, b])}
    ok_story = r["status"] == "answered" and r["answer"] == target
    cat["stories"] += 1; cat["story_wrong"] += not ok_story
    anchor_of = {(a, b): (t, s) for a, b, k, t, s in r["events"]}
    for p, w in gold.items():
        top2 = lg[p[0], p[1]].topk(2).values
        mgn = float(top2[0] - top2[1])
        if pred.get(p) == w:
            cat["gold_correct"] += 1; mg_ok.append(mgn)
        elif p not in pred:
            cat["gold_missing"] += 1; mg_bad.append(mgn)
            cat["missing_and_story_wrong"] += not ok_story
        else:
            x, y = kinship.LEXICON[pred[p]], kinship.LEXICON[w]
            cat["gold_mislabeled"] += 1; mg_bad.append(mgn)
            cat["mislabel:" + ("same_type_other_gender" if x[0] == y[0] else "inverse_type" if kinship.INVERSE_TYPE[x[0]] == y[0] else "other_type")] += 1
    for p, w in pred.items():
        if p in gold:
            continue
        cat["extra"] += 1
        t, s = anchor_of[p]
        # is it a right word bound to a wrong endpoint? (same anchor word stated for a gold pair sharing one end)
        share = [g for g, gw in gold.items() if gw == w and (g[0] == p[0]) != (g[1] == p[1])]
        rev = gold.get((p[1], p[0]))
        cat["extra:" + ("one_endpoint_wrong_same_word" if share else "reversed_direction_of_gold_pair" if rev else "unrelated_pair")] += 1
        if share:
            g = share[0]
            role, own, should = (1, p[1], g[1]) if g[0] == p[0] else (0, p[0], g[0])
            gapptr.append(float(r["person"][t, own, s, role] - r["person"][t, should, s, role]))
        mp = [int(x) for x in r["batch"].mention_positions[0]]
        near = min(mp, key=lambda q_: abs(q_ - t))
        cat["extra_anchor_sentence_differs_from_nearest_mention"] += any(x in SENT for x in toks[min(t, near):max(t, near)])
        cat["extra_and_story_wrong"] += not ok_story
    if i < 14:                                   # per world and direction sensitivity of the pointer margin
        W0, pos = r["W"], r["batch"].mention_positions[0]
        free = (W0 > 0) & (W0 < 1)
        for (a, b, k, t, s) in r["events"]:
            pr = r["person"][t, :, s, 0].clone(); pr[a] = -1e9; rival = int(pr.argmax())
            L = logit(W0.clamp(1e-12, 1 - 1e-7)).detach().requires_grad_()
            with torch.enable_grad():
                r2 = run(story, r["state"], torch.where(free, torch.sigmoid(L), W0))
                g, = torch.autograd.grad(r2["person"][t, rival, s, 0] - r2["person"][t, a, s, 0], L)
            wd[:, 0] += g[0, :, t, pos].abs().sum(-1); wd[:, 1] += g[0, :, pos, t].abs().sum(-1); nev += 1
out = dict(seed=990001, stories=240, kind="distractors k=4, natural test pool", counts=dict(cat),
           pair_logit_margin_top1_minus_top2=dict(correct_gold_pairs=q(mg_ok), wrong_or_missing_gold_pairs=q(mg_bad)),
           wrong_endpoint_pointer_gap_chosen_minus_correct_entity=dict(n=len(gapptr), q=q(gapptr), min=min(gapptr) if gapptr else None),
           pointer_margin_gradient_sum_abs_per_event=dict(events=nev, anchor_to_mention=[round(float(x) / nev, 2) for x in wd[:, 0]],
                                                          mention_to_anchor=[round(float(x) / nev, 2) for x in wd[:, 1]]),
           seconds=round(time.time() - T1, 1))
json.dump(out, open("<WORK>/brain01/probe/probe3_errors.json", "w"), indent=1)
print(json.dumps(out, indent=1))
