"""Private ERGT software reader for the Seed 01 diagnostic (ERGT_READER.md).

The locked NT3 substrate (ergt_text.runtime.KernelSubstrate, kernel "identity",
the `ergt_identity` arm) reads the token sequence. Span and pointer heads read
typed spans and directed relations. The pointer head consumes the substrate's
directed world edge weights E[b, w, i, j] explicitly. The model input is the raw
code string only; targets are used by the loss and never by preprocessing.
"""
from __future__ import annotations

import io
import math
import sys
import tokenize
from dataclasses import dataclass
from pathlib import Path

import torch
import torch.nn.functional as F
from torch import nn

NT3 = Path(__file__).resolve().parents[1] / "nt3"
if str(NT3) not in sys.path:
    sys.path.insert(0, str(NT3))
from ergt_text.runtime import ERGT42Config, KernelSubstrate, identity_fibre  # noqa: E402

SPAN_TYPES = ("position", "record", "key", "field", "condition", "insert_key", "append_record")
BACKGROUND = len(SPAN_TYPES)                 # span class index of background
PREDICATES = ("provides", "component_0", "component_1", "tested_by", "stored_by", "emitted_by", "guards_unseen", "guards_seen")
NULL = len(PREDICATES)                       # pair class index of NULL (score fixed at 0)
STRUCTURAL = {tokenize.NEWLINE: "<NEWLINE>", tokenize.INDENT: "<INDENT>", tokenize.DEDENT: "<DEDENT>"}
OMIT = {tokenize.ENDMARKER, tokenize.NL, tokenize.COMMENT}
OPEN = {"(": ")", "[": "]", "{": "}"}
MAX_TOKENS = 128
MAX_SPAN = 12
WINDOW = 3
SLOTS = 2
DIST_BUCKETS = 8
PAD, UNK = 0, 1


class Unsupported(ValueError):
    """Input the reader refuses (fails closed)."""


# ---------------------------------------------------------------- preprocessing

def tokens_and_spans(code: str):
    """Tokens and all balanced 1..12-token single-line spans (same rule as lab/proposals.py)."""
    if not isinstance(code, str) or not code:
        raise Unsupported("empty or non-string input")
    starts = [0]
    for line in code.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    try:
        raw = [t for t in tokenize.generate_tokens(io.StringIO(code).readline) if t.type not in OMIT]
    except (tokenize.TokenError, IndentationError, SyntaxError) as exc:
        raise Unsupported("malformed input: " + type(exc).__name__) from None
    if not 0 < len(raw) <= MAX_TOKENS:
        raise Unsupported("unsupported length")
    if any(t.type == tokenize.ERRORTOKEN for t in raw):
        raise Unsupported("unsupported token")
    symbols = [STRUCTURAL.get(t.type, t.string) for t in raw]
    spans = []
    for i, left in enumerate(raw):
        stack = []
        for j in range(i, min(i + MAX_SPAN, len(raw))):
            t = raw[j]
            if t.type in STRUCTURAL or t.end[0] != left.start[0]:
                break
            if t.string in OPEN:
                stack.append(OPEN[t.string])
            elif t.string in OPEN.values():
                if not stack or stack.pop() != t.string:
                    break
            if not stack:
                spans.append((i, j + 1, starts[left.start[0] - 1] + left.start[1],
                              starts[t.end[0] - 1] + t.end[1]))
    return symbols, spans


@dataclass
class Vocab:
    symbols: list[str]

    @classmethod
    def fit(cls, codes):
        seen = sorted({s for code in codes for s in tokens_and_spans(code)[0]})
        return cls(["<PAD>", "<UNK>"] + seen)

    def encode(self, symbols):
        index = {s: k for k, s in enumerate(self.symbols)}
        return [index.get(s, UNK) for s in symbols]


@dataclass
class Example:
    uid: str
    code: str
    symbols: list
    ids: list
    unknown: int
    spans: list          # (tok_start, tok_end, char_start, char_end)


def prepare(uid: str, code: str, vocab: Vocab) -> Example:
    symbols, spans = tokens_and_spans(code)
    ids = vocab.encode(symbols)
    return Example(uid, code, symbols, ids, sum(i == UNK for i in ids), spans)


def collate(examples):
    """Model input tensors only: token ids, identity fibres, valid mask, span inventory."""
    size, length = len(examples), max(len(e.ids) for e in examples)
    n_span = max(len(e.spans) for e in examples)
    tokens = torch.zeros(size, length, dtype=torch.long)
    valid = torch.zeros(size, length, dtype=torch.bool)
    fibre = torch.zeros(size, length, 64)
    span_start = torch.zeros(size, n_span, dtype=torch.long)
    span_end = torch.ones(size, n_span, dtype=torch.long)
    span_valid = torch.zeros(size, n_span, dtype=torch.bool)
    for b, e in enumerate(examples):
        n = len(e.ids)
        tokens[b, :n] = torch.tensor(e.ids)
        valid[b, :n] = True
        # The observed identifier code of each occurrence: a fixed charge of its spelling.
        fibre[b, :n] = torch.tensor([identity_fibre(s) for s in e.symbols])
        for a, (ts, te, _, _) in enumerate(e.spans):
            span_start[b, a], span_end[b, a] = ts, te
        span_valid[b, :len(e.spans)] = True
    return dict(tokens=tokens, valid=valid, fibre=fibre, span_start=span_start,
                span_end=span_end, span_valid=span_valid)


def targets_for(example: Example, target: dict):
    """Span class per candidate and directed pair labels among annotated spans (loss only)."""
    by_interval = {}
    for name, (kind, start, end) in target["spans"].items():
        if (start, end) in by_interval:
            raise ValueError("two annotated spans share one interval")
        by_interval[(start, end)] = (name, SPAN_TYPES.index(kind))
    index = {(cs, ce): a for a, (_, _, cs, ce) in enumerate(example.spans)}
    span_label = [BACKGROUND] * len(example.spans)
    node = {}
    for (start, end), (name, kind) in by_interval.items():
        if (start, end) not in index:
            raise ValueError("target interval missing from proposals")
        span_label[index[(start, end)]] = kind
        node[name] = index[(start, end)]
    gold = {}
    for src, pred, dst in target["relations"]:
        key = (node[src], node[dst])
        if key in gold:
            raise ValueError("two predicates on one ordered pair")
        gold[key] = PREDICATES.index(pred)
    pairs = [(a, b, gold.get((a, b), NULL)) for a in node.values() for b in node.values() if a != b]
    return span_label, pairs


# ---------------------------------------------------------------- model

def distance_bucket(offset: torch.Tensor) -> torch.Tensor:
    bucket = torch.log2(offset.abs().clamp_min(1).float()).floor().long().clamp_max(DIST_BUCKETS - 1)
    bucket = torch.where(offset < 0, bucket + DIST_BUCKETS, bucket)
    return torch.where(offset == 0, torch.full_like(bucket, 2 * DIST_BUCKETS), bucket)


class CodeReader(nn.Module):
    def __init__(self, vocab_size: int, hidden: int = 64, sparse_top_k: int = 16) -> None:
        super().__init__()
        config = ERGT42Config(vocab_size=vocab_size, max_tokens=MAX_TOKENS, hidden_dim=hidden,
                              field_steps=3, sparse_top_k=sparse_top_k)
        self.substrate = KernelSubstrate(config, "identity")
        worlds = config.n_worlds
        self.worlds = worlds
        self.length = nn.Embedding(MAX_SPAN + 1, 16)
        self.span_head = nn.Sequential(nn.LayerNorm(3 * hidden + 16), nn.Linear(3 * hidden + 16, 2 * hidden),
                                       nn.SiLU(), nn.Linear(2 * hidden, len(SPAN_TYPES) + 1))
        self.span_proj = nn.Linear(3 * hidden + 16, hidden)
        self.context = nn.Linear((2 * WINDOW + 1) * hidden, hidden)
        self.slot = nn.Parameter(0.02 * torch.randn(SLOTS, hidden))
        self.type_head = nn.Sequential(nn.LayerNorm(hidden), nn.Linear(hidden, 2 * hidden), nn.SiLU(),
                                       nn.Linear(2 * hidden, len(PREDICATES)))
        self.distance = nn.Embedding(2 * DIST_BUCKETS + 1, 16)
        width = 3 * hidden + 16 + 2 * worlds
        self.pointer = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, 2 * hidden), nn.SiLU(),
                                     nn.Linear(2 * hidden, 2))

    # -- shared encoding
    def encode(self, batch, permutation=None):
        state = self.substrate(batch["tokens"], batch["valid"], identity_fibre=batch["fibre"],
                               intervention="full", intervention_seed=0)
        edge = state["world_edge_weight"]                                   # [B, W, T, T]
        if permutation is not None:
            edge = permute_edges(edge, permutation)
        return state, edge

    def heads(self, state, edge, batch):
        psi = state["psi"] * batch["valid"][..., None]
        size, length, hidden = psi.shape
        start, end, span_valid = batch["span_start"], batch["span_end"], batch["span_valid"]
        positions = torch.arange(length)
        member = (positions[None, None] >= start[..., None]) & (positions[None, None] < end[..., None])
        member = member & span_valid[..., None]                             # [B, A, T]
        count = member.sum(-1).clamp_min(1)
        first = psi.gather(1, start[..., None].expand(-1, -1, hidden))
        last = psi.gather(1, (end - 1)[..., None].expand(-1, -1, hidden))
        mean = (member.float() @ psi) / count[..., None]
        span_feat = torch.cat([first, last, mean, self.length((end - start).clamp(0, MAX_SPAN))], -1)
        span_logits = self.span_head(span_feat)                            # [B, A, 8]
        span_state = self.span_proj(span_feat)                             # [B, A, H]

        padded = F.pad(psi, (0, 0, WINDOW, WINDOW))
        window = torch.cat([padded[:, s:s + length] for s in range(2 * WINDOW + 1)], -1)
        anchor = psi + self.context(window)                                # [B, T, H]
        slot_state = anchor[:, :, None] + self.slot[None, None]            # [B, T, S, H]
        type_logits = self.type_head(slot_state)                           # [B, T, S, R]

        # Per-world means of E[i, j] and E[j, i] over tokens j of a span, diagonal and padding excluded.
        m = member.float()
        eye = torch.eye(length, dtype=torch.bool)
        off = (~eye)[None, None] & batch["valid"][:, None, :, None] & batch["valid"][:, None, None, :]
        e = edge * off
        out_sum = e @ m.transpose(1, 2)[:, None]                            # [B, W, T, A]
        in_sum = e.transpose(-1, -2) @ m.transpose(1, 2)[:, None]
        self_in = m.transpose(1, 2)[:, None].expand(-1, 1, -1, -1)         # token i inside span a
        denom = (count[:, None, None, :] - self_in).clamp_min(1)
        empty = (count[:, None, None, :] - self_in) <= 0
        out_mean = (out_sum / denom).masked_fill(empty, 0.0).permute(0, 2, 3, 1)   # [B, T, A, W]
        in_mean = (in_sum / denom).masked_fill(empty, 0.0).permute(0, 2, 3, 1)

        centre = (start + end - 1).float() / 2.0
        offset = (centre[:, None, :] - positions[None, :, None].float()).round().long()
        dist = self.distance(distance_bucket(offset))                       # [B, T, A, 16]
        n_span = start.size(1)
        logits = []
        for s in range(SLOTS):
            q = slot_state[:, :, s][:, :, None].expand(-1, -1, n_span, -1)
            k = span_state[:, None].expand(-1, length, -1, -1)
            feats = torch.cat([q, k, q * k, dist, out_mean, in_mean], -1)
            logits.append(self.pointer(feats))                              # [B, T, A, 2]
        pointer = torch.stack(logits, 2)                                    # [B, T, S, A, 2]
        pointer = pointer.masked_fill(~span_valid[:, None, None, :, None], -1.0e4)
        log_ptr = torch.log_softmax(pointer, dim=3)
        slot_ok = batch["valid"][:, :, None].expand(-1, -1, SLOTS)
        return dict(span_logits=span_logits, type_logits=type_logits,
                    log_src=log_ptr[..., 0], log_dst=log_ptr[..., 1], slot_ok=slot_ok)

    def forward(self, batch, permutation=None):
        state, edge = self.encode(batch, permutation)
        out = self.heads(state, edge, batch)
        out["state"] = state
        return out


def pair_scores(out, b, a_idx, b_idx):
    """score(a, r, b) for one row and given span index lists: [P, R]."""
    t = out["type_logits"][b]                                   # [T, S, R]
    src = out["log_src"][b][:, :, a_idx]                        # [T, S, P]
    dst = out["log_dst"][b][:, :, b_idx]
    total = t[:, :, None, :] + src[..., None] + dst[..., None]  # [T, S, P, R]
    total = total.masked_fill(~out["slot_ok"][b][:, :, None, None], -1.0e4)
    return total.flatten(0, 1).amax(0)                          # [P, R]


def balanced_ce(logits, labels, negative_class):
    """Average positive and negative CE separately, then average the nonempty groups."""
    losses = F.cross_entropy(logits, labels, reduction="none")
    groups = [losses[labels != negative_class], losses[labels == negative_class]]
    groups = [g.mean() for g in groups if g.numel()]
    return torch.stack(groups).mean()


def geometry_penalty(state, valid):
    """The NT3 regularizer of ergt_text/model.py (ERGTText.loss `physics`), unchanged."""
    conservation = ((state["world_transport"].sum(-1) - 1.0).abs()
                    * valid[:, None, :].float()).sum() / valid.sum().clamp_min(1) \
        / state["world_transport"].size(1)
    world_entropy = F.relu(0.45 - state["world_usage_entropy"]).square()
    diversity = F.relu(0.12 - state["world_geometry_diversity"]).square()
    return (state["bulk_boundary_loss"] + conservation + world_entropy + diversity) / 4.0


def losses(out, batch, labels):
    span_terms, pair_terms = [], []
    for b, (span_label, pairs) in enumerate(labels):
        n = len(span_label)
        span_terms.append(balanced_ce(out["span_logits"][b, :n],
                                      torch.tensor(span_label), BACKGROUND))
        a_idx = torch.tensor([p[0] for p in pairs])
        b_idx = torch.tensor([p[1] for p in pairs])
        scores = pair_scores(out, b, a_idx, b_idx)
        scores = torch.cat([scores, torch.zeros_like(scores[:, :1])], -1)   # NULL scored 0
        pair_terms.append(balanced_ce(scores, torch.tensor([p[2] for p in pairs]), NULL))
    span = torch.stack(span_terms).mean()
    pair = torch.stack(pair_terms).mean()
    geometry = geometry_penalty(out["state"], batch["valid"]).mean()
    return span, pair, geometry


# ---------------------------------------------------------------- intervention and decoding

def permutation_for(examples, seed: int):
    """One seeded permutation of valid token indices per row (padding stays in place)."""
    length = max(len(e.ids) for e in examples)
    perms = []
    for b, e in enumerate(examples):
        g = torch.Generator().manual_seed(seed * 1000003 + b + sum(map(ord, e.uid)))
        n = len(e.ids)
        p = torch.arange(length)
        p[:n] = torch.randperm(n, generator=g)
        perms.append(p)
    return torch.stack(perms)


def permute_edges(edge, perm):
    """E'[w, i, j] = E[w, p(i), p(j)] on both axes of every world; diagonal maps to diagonal."""
    size, worlds, length, _ = edge.shape
    rows = perm[:, None, :, None].expand(size, worlds, length, length)
    edge = edge.gather(2, rows)
    cols = perm[:, None, None, :].expand(size, worlds, length, length)
    return edge.gather(3, cols)


@torch.no_grad()
def decode(out, examples, block: int = 64):
    """Argmax spans and directed labels; exact ties stay unresolved; no gold anywhere."""
    results, raw = [], []
    for b, e in enumerate(examples):
        n = len(e.spans)
        logits = out["span_logits"][b, :n]
        top2 = logits.topk(2, -1)
        cls = top2.indices[:, 0]
        tie = top2.values[:, 0] == top2.values[:, 1]
        fg = [a for a in range(n) if int(cls[a]) != BACKGROUND and not bool(tie[a])]
        if not fg:
            results.append({"id": e.uid, "abstain": True})
            raw.append({"id": e.uid, "foreground": 0, "pair_logits": []})
            continue
        spans = {f"s{a}": [SPAN_TYPES[int(cls[a])], e.spans[a][2], e.spans[a][3]] for a in fg}
        pairs = [(x, y) for x in fg for y in fg if x != y]
        relations, logit_rows = [], []
        for k in range(0, len(pairs), block):
            chunk = pairs[k:k + block]
            s = pair_scores(out, b, torch.tensor([p[0] for p in chunk]), torch.tensor([p[1] for p in chunk]))
            s = torch.cat([s, torch.zeros_like(s[:, :1])], -1)
            for (x, y), row in zip(chunk, s):
                logit_rows.append(row.tolist())
                best = row.topk(2)
                if best.values[0] == best.values[1] or int(best.indices[0]) == NULL:
                    continue
                relations.append([f"s{x}", PREDICATES[int(best.indices[0])], f"s{y}"])
        results.append({"id": e.uid, "spans": spans, "relations": relations})
        raw.append({"id": e.uid, "foreground": len(fg), "pair_logits": logit_rows,
                    "span_logits": logits.tolist()})
    return results, raw


def parameter_count(model):
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


def edge_parameters(model):
    """Substrate parameters upstream of the world edge weights (connection laws, gate, observables)."""
    return [(n, p) for n, p in model.substrate.named_parameters() if p.requires_grad]
