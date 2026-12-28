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


from collections import defaultdict, Counter
import math


def sites_of(story):
    """observable only: kinship-word tokens x up to 4 nearest mentions within 8 tokens"""
    toks, out = story.tokens, []
    mask = lambda x: "X" if x.startswith("[") else x
    for p, tok in enumerate(toks):
        if tok not in KW:
            continue
        sig = (tuple(mask(x) for x in (("<s>",) * 3 + toks[:p])[-3:]), tok, tuple(mask(x) for x in (toks[p + 1:] + ("</s>",) * 3)[:3]))
        near = sorted((mp for mp in story.mention_positions if 0 < abs(mp - p) <= 8), key=lambda mp: (abs(mp - p), mp))[:4]
        out += [(p, mp, (sig, mp - p)) for mp in near]
    return out


def regime(label, rows, n_later, donor_sizes, tag):
    read = []
    t = time.time()
    with torch.inference_mode():
        for i, row in enumerate(rows):
            story, gold, target = prep(row, f"{tag}-{i}")
            r = run(story)
            read.append((story, gold, target, r))
    ok = [r["status"] == "answered" and r["answer"] == tg for _, _, tg, r in read]
    later = list(range(len(rows) - n_later, len(rows)))
    print(f"C[{label}] stories {len(rows)} read s {round(time.time() - t, 1)} reader correct share {round(sum(ok) / len(ok), 3)} later wrong {sum(not ok[i] for i in later)} of {len(later)}")
    ev = [(s, e) for s, g, tg, r in read for e in r["events"]]
    cls = Counter(("name" if s.tokens[e[3]].startswith("[") else "kinword" if s.tokens[e[3]] in KW else "punct" if not s.tokens[e[3]][0].isalnum() else "other") + ("|near" if any(x in KW for x in s.tokens[max(0, e[3] - 3):e[3] + 4]) else "|far") for s, e in ev)
    print(f"C[{label}] anchor token class of {len(ev)} emitted relations: {dict(cls)}")
    for nd in donor_sizes:
        obs = defaultdict(lambda: defaultdict(set))
        for i in range(nd):
            story, gold, target, r = read[i]
            elig = {(p, mp): key for p, mp, key in sites_of(story)}
            pos = r["batch"].mention_positions[0]
            for (a, b, k, tt, s) in r["events"]:
                if gold.get((a, b)) != kinship.WORDS[k - 1]:
                    continue                                   # only independently checked (here: gold-correct) bindings
                for role, own in ((0, a), (1, b)):
                    idx = (r["ent"] == own).nonzero()[:, 0]
                    mp = int(pos[idx[r["logp"][tt, idx, s, role].argmax()]])
                    key = elig.get((tt, mp))
                    if key is None:
                        continue
                    for w in range(8):
                        for d, (x, y) in (("a2m", (tt, mp)), ("m2a", (mp, tt))):
                            v = float(r["W"][0, w, x, y])
                            if 0 < v < 1:
                                obs[(key, w, d)][f"root{i}"].add(v)
        view = {k: [(root, next(iter(v))) for root, v in sorted(g.items())] for k, g in obs.items()
                if len(g) >= 2 and all(len(v) == 1 for v in g.values())}
        tot = Counter(); deltas = []; rawgap = []; trans = Counter()
        for i in later:
            story, gold, target, r = read[i]
            W2, changed, eligible, matched = r["W"].clone(), 0, 0, 0
            for p, mp, key in sites_of(story):
                for w in range(8):
                    for d, (x, y) in (("a2m", (p, mp)), ("m2a", (mp, p))):
                        eligible += 1
                        sup = view.get((key, w, d))
                        if sup is None:
                            continue
                        matched += 1
                        before = float(W2[0, w, x, y])
                        if not 0 < before < 1:
                            continue
                        lo = math.log(before) - math.log1p(-before)
                        rawgap.append(abs(sum(math.log(v) - math.log1p(-v) for _, v in sup) / len(sup) - lo))
                        after = shift(before, sup)
                        if after != before:
                            W2[0, w, x, y] = after
                            if float(W2[0, w, x, y]) != before:
                                changed += 1
                                deltas.append(abs(math.log(after) - math.log1p(-after) - lo))
            tot["stories"] += 1; tot["eligible_cells"] += eligible; tot["matched_cells"] += matched; tot["changed_cells"] += changed
            tot["stories_with_match"] += matched > 0; tot["stories_with_change"] += changed > 0
            if changed:
                with torch.inference_mode():
                    r2 = run(story, r["state"], W2)
                tot["stories_table_changed"] += int(not torch.equal(r2["table"], r["table"]))
                tot["table_cells_changed"] += int((r2["table"] != r["table"]).sum())
                good = lambda rr: sum(bool(int(rr["table"][a, b])) and kinship.WORDS[int(rr["table"][a, b]) - 1] == w for (a, b), w in gold.items())
                g0, g1 = good(r), good(r2)
                tot["gold_relations_gained"] += max(0, g1 - g0); tot["gold_relations_lost"] += max(0, g0 - g1)
                ok2 = r2["status"] == "answered" and r2["answer"] == target
                tot["answer_changed"] += int((r2["answer"], r2["status"]) != (r["answer"], r["status"]))
                trans[("C_ok" if ok[i] else "C_wrong") + "->" + ("D_ok" if ok2 else "D_wrong")] += 1
            else:
                trans[("C_ok" if ok[i] else "C_wrong") + "->no cell changed"] += 1
        print(f"C[{label}] donors {nd} view keys {len(view)} | {dict(tot)}")
        print(f"C[{label}] donors {nd} | raw |mean donor logodds - current| q05..q95 {q(rawgap)} | applied |step| {q(deltas)} | share clamped at .20 {round(sum(d > .1999 for d in deltas) / max(1, len(deltas)), 3)} | transitions {dict(trans)}", flush=True)


regime("natural test pool", make(990001, 240, pools), 140, (100,), "probe-n")
small = {k: sorted(v)[:2] for k, v in pools.items()}
regime("restricted pool, 2 templates per word and gender", make(990002, 140, small), 80, (2, 20, 60), "probe-r")
print("pool sizes: keys", len(pools), "templates per key q", q([len(v) for v in pools.values()]))
print("total s", round(time.time() - T0, 1))
