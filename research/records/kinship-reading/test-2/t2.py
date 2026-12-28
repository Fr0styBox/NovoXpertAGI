"""Test 2 harness: cross-domain lesson transfer (shop -> device -> reboot). Sandbox copy of the NT3 code in ./pkg,
with the kinship lexicon replaced in memory by three numbering relations. Stages: gen | train | eval."""
from __future__ import annotations
import json, random, sys, time, math, hashlib
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "pkg"))
import torch
torch.set_num_threads(int(__import__("os").environ.get("T2_THREADS", "1")))
from ergt_text import kinship

# ---------------- relation lexicon (replaces kinship in memory only) ----------------
LEX = {"issuer": ("iss", "x"), "issued": ("inv-iss", "x"), "container": ("cont", "x"), "member": ("inv-cont", "x"),
       "resetter": ("rst", "x"), "reset_stream": ("inv-rst", "x")}
kinship.LEXICON.clear(); kinship.LEXICON.update(LEX)
kinship.WORDS = tuple(LEX)
kinship.WORD_INDEX = {w: i + 1 for i, w in enumerate(kinship.WORDS)}
kinship.N_CLASSES = len(kinship.WORDS) + 1
kinship.WORD_OF = {v: k for k, v in LEX.items()}
kinship.INVERSE_TYPE = {"iss": "inv-iss", "inv-iss": "iss", "cont": "inv-cont", "inv-cont": "cont",
                        "rst": "inv-rst", "inv-rst": "rst"}
from ergt_text import data, model as M, wordvec  # noqa: E402
from ergt_text.train import lr_multiplier  # noqa: E402

# ---------------- generator ----------------
NOUNS = {
    "shop": dict(stream=["order stream", "receipt series", "invoice book", "ticket roll"],
                 issuer=["store", "branch", "till", "register", "checkout", "franchise office"],
                 container=["mall", "retail group", "district", "franchise", "chain"],
                 when=["every morning", "at the end of each day", "when the shop closes"],
                 filler=["customers queue at lunch time .", "the shelves are restocked on monday .",
                         "a new promotion starts this week .", "the manager checks the stock ."]),
    "device": dict(stream=["message stream", "packet log", "event feed", "telemetry channel"],
                   issuer=["gateway", "controller", "hub", "node", "sensor board"],
                   container=["network", "cluster", "site", "fleet", "building"],
                   when=["after every reboot", "whenever the power fails", "after each firmware update"],
                   filler=["the firmware was updated last night .", "signal strength drops near the wall .",
                           "the battery is replaced every year .", "an engineer inspects the antenna ."]),
}
FRAMES = {
    "train": {"issuer": ["the {a} [A] takes its numbers from the {b} [B] .",
                         "the {b} [B] assigns the numbers of the {a} [A] .",
                         "every item of the {a} [A] is numbered by the {b} [B] ."],
              "container": ["the {a} [A] is part of the {b} [B] .", "the {b} [B] includes the {a} [A] .",
                            "the {a} [A] belongs to the {b} [B] ."],
              "resetter": ["the {b} [B] restarts the count of the {a} [A] {w} .",
                           "the numbers of the {a} [A] go back to one {w} at the {b} [B] ."]},
    "para": {"issuer": ["the {b} [B] hands out the sequence values used by the {a} [A] .",
                        "the {a} [A] draws its counter from the {b} [B] ."],
             "container": ["the {a} [A] sits inside the {b} [B] .", "the {b} [B] groups the {a} [A] with others ."],
             "resetter": ["the {b} [B] wipes the counter of the {a} [A] {w} ."]},
}


def make_story(rng, sid, domain, frames, kind, reset):
    """kind SAME/DIFF; reset True adds a reset touching S1 or S2 by an issuer on its chain."""
    nz = NOUNS[domain]
    names = []
    def new():
        names.append(f"x{rng.randrange(10**6)}"); return len(names) - 1
    S1, S2 = new(), new()
    edges = []                                     # (a, b, word): b is the word of a
    def chain(s, top, length):
        cur = s; nodes = []
        for i in range(length - 1):
            nxt = new(); edges.append((cur, nxt, "issuer")); nodes.append(nxt); cur = nxt
        edges.append((cur, top, "issuer")); nodes.append(top); return nodes
    if kind == "SAME":
        T = new(); c1 = chain(S1, T, rng.choice([1, 2, 3])); c2 = chain(S2, T, rng.choice([1, 2, 3])); tops = (T, T)
    else:
        T1, T2 = new(), new(); c1 = chain(S1, T1, rng.choice([1, 2, 3])); c2 = chain(S2, T2, rng.choice([1, 2, 3]))
        C = new(); edges += [(T1, C, "container"), (T2, C, "container")]; tops = (T1, T2)
    if rng.random() < 0.5:                          # organisational distractor
        C2 = new(); edges.append((rng.choice([S1, S2]), C2, "container"))
    if reset:
        s, ch = (S1, c1) if rng.random() < 0.5 else (S2, c2)
        edges.append((s, rng.choice(ch), "resetter"))
    issuers = {b for a, b, w in edges if w == "issuer"} | {a for a, b, w in edges if w == "issuer" and a not in (S1, S2)}
    # sentences
    sents = []
    for a, b, w in edges:
        role = lambda e: "stream" if e in (S1, S2) else ("issuer" if e in issuers else "container")
        tpl = rng.choice(frames[w])
        sents.append(tpl.replace("{a}", rng.choice(nz[role(a)])).replace("{b}", rng.choice(nz[role(b)]))
                     .replace("{w}", rng.choice(nz["when"])).replace("[A]", f"[{names[a]}]").replace("[B]", f"[{names[b]}]"))
    sents += rng.sample(nz["filler"], rng.randint(1, 2))
    rng.shuffle(sents)
    tokens, mpos, ment = [], [], []
    idx = {f"[{n}]": i for i, n in enumerate(names)}
    for raw in data.TOKEN_PATTERN.findall(" ".join(sents)):
        if raw in idx:
            mpos.append(len(tokens)); ment.append(idx[raw]); tokens.append(raw)
        else:
            tokens.append(raw.lower())
    if kind == "DIFF":
        gold = "NOT"
    else:
        gold = "ABSTAIN" if reset else "DUP"
    st = data.Story(story_id=sid, hops=len(edges), tokens=tuple(tokens), names=tuple(names),
                    genders=tuple("x" for _ in names), mention_positions=tuple(mpos), mention_entities=tuple(ment),
                    edges=tuple(edges), query=(S1, S2), target="issuer", templates=(), answerable=gold != "ABSTAIN",
                    kind=f"{domain}/{kind}/{'reset' if reset else 'plain'}")
    return st, gold


def panel(name, n, seed):
    rng = random.Random(seed); out = []
    for i in range(n):
        if name == "train" or name == "A_dev":
            dom, fr = "shop", FRAMES["train"]; kind = rng.choice(["SAME", "DIFF"]); reset = rng.random() < (0.3 if name == "train" else 0.2)
        elif name == "B_shared":
            dom, fr = "device", FRAMES["train"]; kind = rng.choice(["SAME", "DIFF"]); reset = rng.random() < 0.2
        elif name == "B_para":
            dom, fr = "device", FRAMES["para"]; kind = rng.choice(["SAME", "DIFF"]); reset = rng.random() < 0.2
        elif name == "C_reset":
            dom, fr = "device", FRAMES["train"]; kind = "SAME"; reset = i % 2 == 0
        st, gold = make_story(rng, f"{name}-{i:04d}", dom, fr, kind, reset)
        out.append((st, gold))
    return out


PANELS = {"train": (4000, 1001), "A_dev": (300, 2002), "B_shared": (300, 3003), "B_para": (300, 4004), "C_reset": (300, 5005)}

# ---------------- lessons over relation types ----------------
LESSON_TEXT = "order numbers are unique only within the store or till that issues them"
LESSON_WORDS = {"order", "numbers", "unique", "store", "till", "issues"}


def graph_from_edges(edges):
    iss, rst = defaultdict(set), defaultdict(set)
    for a, b, w in edges:
        if w == "issuer": iss[a].add(b)
        elif w == "issued": iss[b].add(a)
        elif w == "resetter": rst[a].add(b)
        elif w == "reset_stream": rst[b].add(a)
    return iss, rst


def tops(iss, s):
    if not iss.get(s): return None
    seen, stack, out = {s}, [s], set()
    while stack:
        x = stack.pop(); nxt = iss.get(x, set()) - seen
        if not iss.get(x): out.add(x)
        for y in nxt: seen.add(y); stack.append(y)
    return out if len(out) == 1 else None


def decide(edges, q, version):
    iss, rst = graph_from_edges(edges)
    t1, t2 = tops(iss, q[0]), tops(iss, q[1])
    if t1 is None or t2 is None: return "ABSTAIN"
    if t1 != t2: return "NOT"
    if version == "v2" and (rst.get(q[0]) or rst.get(q[1])): return "ABSTAIN"
    return "DUP"


def struct_fires(edges, q):
    iss, _ = graph_from_edges(edges); return bool(iss.get(q[0])) and bool(iss.get(q[1]))


def lex_fires(st):
    return len(LESSON_WORDS & set(st.tokens)) >= 2


def score(pred, gold):
    if pred == gold: return "correct"
    if pred == "ABSTAIN": return "abstain"
    return "wrong_accept"


# ---------------- train / eval ----------------
def build(kind, vocab, hidden):
    if kind == "ergt":
        return M.build_model("ergt_identity", len(vocab), symbols=vocab.symbols, word_vectors="glove100_50k",
                             hidden_dim=hidden, field_steps=3, sparse_top_k=16, reader="pair", physics_weight=0.1)
    return M.build_model("arm_b", len(vocab), symbols=vocab.symbols, word_vectors="glove100_50k",
                         hidden_dim=hidden, layers=4, heads=4, reader="pair", dropout=0.1)


def vocabulary(train):
    return data.Vocabulary.fit(train, extra_words=wordvec.words("glove100_50k"))


def read_edges(mdl, stories, vocab):
    mdl.eval(); out = []
    with torch.no_grad():
        for i in range(0, len(stories), 32):
            chunk = stories[i:i + 32]
            b = data.collate(chunk, vocab)
            pred = mdl(b)["pair_logits"].argmax(-1)
            for j, st in enumerate(chunk):
                n = len(st.names)
                out.append([(a, c, kinship.WORDS[int(pred[j, a, c]) - 1]) for a in range(n) for c in range(n)
                            if a != c and int(pred[j, a, c]) > 0])
    return out


def main():
    stage = sys.argv[1]
    if stage == "gen":
        for name, (n, seed) in PANELS.items():
            p = panel(name, n, seed)
            for st, gold in p:
                assert decide(st.gold_edges(), st.query, "v2") == gold, st.story_id
            print(name, len(p), Counter(g for _, g in p), Counter(st.kind for st, _ in p).most_common(3),
                  "max tokens", max(len(st.tokens) for st, _ in p))
        return
    kind, seed, steps, hidden = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    out = HERE / "runs" / f"{kind}_s{seed}"; out.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(seed); random.seed(seed)
    train = [st for st, _ in panel("train", *PANELS["train"])]
    vocab = vocabulary(train)
    mdl = build(kind, vocab, hidden)
    lr, batch = (2.5e-3, 8) if kind == "ergt" else (5.0e-4, 32)
    opt = torch.optim.AdamW(mdl.parameters(), lr=lr)
    gen = random.Random(seed); order = []; t0 = time.time(); log = []
    for step in range(1, steps + 1):
        if len(order) < batch:
            f = list(range(len(train))); gen.shuffle(f); order = f + order
        chunk = [train[order.pop()] for _ in range(batch)]
        b = data.collate(chunk, vocab, offset=gen.randrange(0, 33), generator=gen)
        mdl.train()
        for g in opt.param_groups: g["lr"] = lr * lr_multiplier(step, steps)
        opt.zero_grad(set_to_none=True)
        loss, parts = mdl.loss(b)
        loss.backward(); torch.nn.utils.clip_grad_norm_(mdl.parameters(), 1.0); opt.step()
        if step % 100 == 0 or step == 1:
            log.append({"step": step, "sec": round(time.time() - t0, 1), **{k: round(v, 4) for k, v in parts.items()}})
            print(kind, seed, log[-1], flush=True)
    train_sec = time.time() - t0
    res = {"kind": kind, "seed": seed, "steps": steps, "batch": batch, "lr": lr, "hidden": hidden,
           "parameters": sum(p.numel() for p in mdl.parameters()), "train_seconds": round(train_sec, 1),
           "threads": torch.get_num_threads(), "log": log, "panels": {}}
    for name in ("A_dev", "B_shared", "B_para", "C_reset"):
        p = panel(name, *PANELS[name]); stories = [st for st, _ in p]
        reads = read_edges(mdl, stories, vocab)
        c = Counter(); cases = []
        for (st, gold), e in zip(p, reads):
            gold_set = set(st.gold_edges()); ok = set(e) == gold_set
            c["graph_exact"] += ok
            arms = {"NAIVE": "DUP", "v1_STRUCT": decide(e, st.query, "v1") if struct_fires(e, st.query) else "DUP",
                    "v2_STRUCT": decide(e, st.query, "v2") if struct_fires(e, st.query) else "DUP",
                    "v2_LEX": decide(e, st.query, "v2") if lex_fires(st) else "DUP",
                    "v2_GOLD": decide(st.gold_edges(), st.query, "v2")}
            c["struct_fires"] += struct_fires(e, st.query); c["lex_fires"] += lex_fires(st)
            for a, pred in arms.items():
                c[f"{a}:{score(pred, gold)}"] += 1
            cases.append({"case": hashlib.sha256(st.story_id.encode()).hexdigest()[:8], "kind": st.kind, "gold": gold,
                          **{a: arms[a] for a in arms}, "graph_exact": ok})
        res["panels"][name] = {"n": len(p), "gold": dict(Counter(g for _, g in p)), **dict(c), "cases": cases}
        print(kind, seed, name, {k: v for k, v in c.items() if "correct" in k or k in ("graph_exact",)}, flush=True)
    res["total_seconds"] = round(time.time() - t0, 1)
    (out / "result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
