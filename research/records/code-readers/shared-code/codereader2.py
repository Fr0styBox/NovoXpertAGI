"""Seed 02 reader: the Seed 01 reader with two predeclared changes and an arm switch.

1. Identifier abstraction, as NT3 did for person names. The vocabulary is fixed by the language
   (keywords, builtins, a fixed list of container methods, operators, structure tokens), not fitted
   to data. Every other identifier becomes `<id>` (`<attr>` after a dot), strings `<str>`, numbers
   `<num>`. Which identifier it is lives only in the identity fibre of an alias symbol; aliases are
   drawn at random for every training step (NT3 `person_symbols`) and fixed by the row id otherwise.
2. Contextual span typing. Token state h = psi + local window context (+ edge context in edge arms).
   Edge context per world: sum_j E[w,i,j] psi_j and sum_j E[w,j,i] psi_j (diagonal, padding excluded).
   Span head, slot anchors and pointer all read h.

Arm switch: kernel in {identity, geometry}; use_edges False replaces E by zeros before every head
(same parameters, same code path), i.e. the NT3 `ergt_identity_noedge` control.
"""
from __future__ import annotations

import builtins
import hashlib
import io
import keyword
import random
import sys
import token as tokmod
import tokenize
from pathlib import Path

import torch
import torch.nn.functional as F
from torch import nn

SEED01_READER = Path(__file__).resolve().parent / "reader"
sys.path.insert(0, str(SEED01_READER))
import codereader as cr  # noqa: E402  (Seed 01 reader, unchanged; also puts NT3 on sys.path)
sys.path.pop(0)
from ergt_text.runtime import ERGT42Config, KernelSubstrate, identity_fibre  # noqa: E402

SPAN_TYPES, PREDICATES, BACKGROUND, NULL = cr.SPAN_TYPES, cr.PREDICATES, cr.BACKGROUND, cr.NULL
MAX_TOKENS, MAX_SPAN, WINDOW, SLOTS, DIST_BUCKETS = cr.MAX_TOKENS, cr.MAX_SPAN, cr.WINDOW, cr.SLOTS, cr.DIST_BUCKETS
PAD, UNK = 0, 1
ABSTRACT = ("<id>", "<attr>", "<str>", "<num>")
METHODS = ("add", "append", "extend", "update", "get", "pop", "insert", "remove", "discard",
           "setdefault", "items", "keys", "values", "copy", "clear")
ALIAS_SYMBOLS = 100_000
Unsupported = cr.Unsupported


def fixed_vocabulary():
    words = set(keyword.kwlist) | set(getattr(keyword, "softkwlist", [])) | \
        {n for n in dir(builtins) if not n.startswith("_")} | set(METHODS) | \
        set(tokmod.EXACT_TOKEN_TYPES) | set(cr.STRUCTURAL.values())
    return ["<PAD>", "<UNK>"] + list(ABSTRACT) + sorted(words - set(ABSTRACT))


VOCAB = fixed_vocabulary()
INDEX = {s: k for k, s in enumerate(VOCAB)}


def abstract(code):
    """(symbols, alias keys or None, spans). Alias key = (class, spelling) for abstracted tokens."""
    symbols, spans = cr.tokens_and_spans(code)
    raw = [t for t in tokenize.generate_tokens(io.StringIO(code).readline) if t.type not in cr.OMIT]
    out, keys = [], []
    for k, t in enumerate(raw):
        s = symbols[k]
        if t.type == tokenize.NAME and not keyword.iskeyword(t.string) and \
                not keyword.issoftkeyword(t.string):
            after_dot = k > 0 and raw[k - 1].string == "."
            if after_dot and t.string in METHODS:
                out.append(s); keys.append(None)
            elif after_dot:
                out.append("<attr>"); keys.append(("attr", t.string))
            elif t.string in INDEX and not t.string.startswith("_"):
                out.append(s); keys.append(None)
            else:
                out.append("<id>"); keys.append(("id", t.string))
        elif t.type == tokenize.STRING:
            out.append("<str>"); keys.append(("str", t.string))
        elif t.type == tokenize.NUMBER:
            out.append("<num>"); keys.append(("num", t.string))
        else:
            out.append(s); keys.append(None)
    return out, keys, spans


class Example(cr.Example):
    pass


def prepare(uid, code):
    symbols, keys, spans = abstract(code)
    ids = [INDEX.get(s, UNK) for s in symbols]
    e = cr.Example(uid, code, symbols, ids, sum(i == UNK for i in ids), spans)
    e.alias_keys = keys
    return e


def alias_symbols(e, rng=None):
    """Distinct alias symbols per distinct (class, spelling) of one row; random if rng given."""
    distinct = list(dict.fromkeys(k for k in e.alias_keys if k is not None))
    if rng is None:
        rng = random.Random(int.from_bytes(hashlib.blake2b(e.uid.encode(), digest_size=8).digest(), "big"))
    numbers = rng.sample(range(ALIAS_SYMBOLS), len(distinct))
    return {k: f"[alias_{n}]" for k, n in zip(distinct, numbers)}


def collate(examples, rng=None):
    batch = cr.collate(examples)
    for b, e in enumerate(examples):
        alias = alias_symbols(e, rng)
        batch["fibre"][b, :len(e.ids)] = torch.tensor(
            [identity_fibre(alias[k] if k is not None else s) for s, k in zip(e.symbols, e.alias_keys)])
    return batch


class CodeReader2(nn.Module):
    def __init__(self, kernel="identity", use_edges=True, hidden=64, sparse_top_k=16):
        super().__init__()
        config = ERGT42Config(vocab_size=len(VOCAB), max_tokens=MAX_TOKENS, hidden_dim=hidden,
                              field_steps=3, sparse_top_k=sparse_top_k)
        self.substrate = KernelSubstrate(config, kernel)
        self.kernel, self.use_edges, self.worlds = kernel, use_edges, config.n_worlds
        w = config.n_worlds
        self.local = nn.Linear((2 * WINDOW + 1) * hidden, hidden)
        self.edge_ctx = nn.Linear(2 * w * hidden, hidden)
        self.norm = nn.LayerNorm(hidden)
        self.length = nn.Embedding(MAX_SPAN + 1, 16)
        span_in = 3 * hidden + 16
        self.span_head = nn.Sequential(nn.LayerNorm(span_in), nn.Linear(span_in, 2 * hidden), nn.SiLU(),
                                       nn.Linear(2 * hidden, len(SPAN_TYPES) + 1))
        self.span_proj = nn.Linear(span_in, hidden)
        self.slot = nn.Parameter(0.02 * torch.randn(SLOTS, hidden))
        self.type_head = nn.Sequential(nn.LayerNorm(hidden), nn.Linear(hidden, 2 * hidden), nn.SiLU(),
                                       nn.Linear(2 * hidden, len(PREDICATES)))
        self.distance = nn.Embedding(2 * DIST_BUCKETS + 1, 16)
        width = 3 * hidden + 16 + 2 * w
        self.pointer = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, 2 * hidden), nn.SiLU(),
                                     nn.Linear(2 * hidden, 2))

    def encode(self, batch, permutation=None):
        state = self.substrate(batch["tokens"], batch["valid"], identity_fibre=batch["fibre"],
                               intervention="full", intervention_seed=0)
        edge = state["world_edge_weight"]
        if not self.use_edges:
            edge = torch.zeros_like(edge)
        if permutation is not None:
            edge = cr.permute_edges(edge, permutation)
        return state, edge

    def heads(self, state, edge, batch):
        valid = batch["valid"]
        psi = state["psi"] * valid[..., None]
        size, length, hidden = psi.shape
        padded = F.pad(psi, (0, 0, WINDOW, WINDOW))
        window = torch.cat([padded[:, s:s + length] for s in range(2 * WINDOW + 1)], -1)
        eye = torch.eye(length, dtype=torch.bool)
        off = (~eye)[None, None] & valid[:, None, :, None] & valid[:, None, None, :]
        e = edge * off                                                       # [B, W, T, T]
        out_ctx = (e @ psi[:, None]).permute(0, 2, 1, 3).reshape(size, length, -1)
        in_ctx = (e.transpose(-1, -2) @ psi[:, None]).permute(0, 2, 1, 3).reshape(size, length, -1)
        h = self.norm(psi + self.local(window) + self.edge_ctx(torch.cat([out_ctx, in_ctx], -1)))
        h = h * valid[..., None]

        start, end, span_valid = batch["span_start"], batch["span_end"], batch["span_valid"]
        positions = torch.arange(length)
        member = (positions[None, None] >= start[..., None]) & (positions[None, None] < end[..., None])
        member = member & span_valid[..., None]
        count = member.sum(-1).clamp_min(1)
        first = h.gather(1, start[..., None].expand(-1, -1, hidden))
        last = h.gather(1, (end - 1)[..., None].expand(-1, -1, hidden))
        mean = (member.float() @ h) / count[..., None]
        span_feat = torch.cat([first, last, mean, self.length((end - start).clamp(0, MAX_SPAN))], -1)
        span_logits = self.span_head(span_feat)
        span_state = self.span_proj(span_feat)

        slot_state = h[:, :, None] + self.slot[None, None]
        type_logits = self.type_head(slot_state)

        m = member.float()
        out_sum = e @ m.transpose(1, 2)[:, None]
        in_sum = e.transpose(-1, -2) @ m.transpose(1, 2)[:, None]
        self_in = m.transpose(1, 2)[:, None].expand(-1, 1, -1, -1)
        denom = (count[:, None, None, :] - self_in).clamp_min(1)
        empty = (count[:, None, None, :] - self_in) <= 0
        out_mean = (out_sum / denom).masked_fill(empty, 0.0).permute(0, 2, 3, 1)
        in_mean = (in_sum / denom).masked_fill(empty, 0.0).permute(0, 2, 3, 1)
        centre = (start + end - 1).float() / 2.0
        offset = (centre[:, None, :] - positions[None, :, None].float()).round().long()
        dist = self.distance(cr.distance_bucket(offset))
        n_span = start.size(1)
        logits = []
        for s in range(SLOTS):
            q = slot_state[:, :, s][:, :, None].expand(-1, -1, n_span, -1)
            k = span_state[:, None].expand(-1, length, -1, -1)
            logits.append(self.pointer(torch.cat([q, k, q * k, dist, out_mean, in_mean], -1)))
        pointer = torch.stack(logits, 2).masked_fill(~span_valid[:, None, None, :, None], -1.0e4)
        log_ptr = torch.log_softmax(pointer, dim=3)
        slot_ok = valid[:, :, None].expand(-1, -1, SLOTS)
        return dict(span_logits=span_logits, type_logits=type_logits,
                    log_src=log_ptr[..., 0], log_dst=log_ptr[..., 1], slot_ok=slot_ok)

    def forward(self, batch, permutation=None):
        state, edge = self.encode(batch, permutation)
        out = self.heads(state, edge, batch)
        out["state"] = state
        return out


targets_for, losses, decode, permutation_for = cr.targets_for, cr.losses, cr.decode, cr.permutation_for
parameter_count = cr.parameter_count
