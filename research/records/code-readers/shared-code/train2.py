"""Seed 02 bounded fit: one arm, one seed, invented training rows only. CPU FP32, AdamW 1e-3."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
import time
from pathlib import Path

import torch

import codereader2 as c2

sys.path.insert(0, str(c2.SEED01_READER))
from train import peak_working_set_mib  # noqa: E402  (Seed 01 helper)
sys.path.pop(0)

LR = 1.0e-3
MICROBATCH = 4
MAX_UPDATES = 320
MAX_TRAIN_SECONDS = 9000.0
GEOMETRY_WEIGHT = 0.1
GEOMETRY_PARAMETER = "substrate.world_log_scale"
ARMS = {"A1": ("identity", True), "A2": ("identity", False), "A3": ("geometry", True)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", type=Path, required=True)
    cli.add_argument("--arm", choices=sorted(ARMS), required=True)
    cli.add_argument("--seed", type=int, required=True)
    cli.add_argument("--out", type=Path, required=True)
    a = cli.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.manual_seed(a.seed)
    kernel, use_edges = ARMS[a.arm]
    log = dict(arm=a.arm, kernel=kernel, use_edges=use_edges, seed=a.seed, lr=LR, microbatch=MICROBATCH,
               max_updates=MAX_UPDATES, max_train_seconds=MAX_TRAIN_SECONDS, geometry_weight=GEOMETRY_WEIGHT,
               torch=torch.__version__, device="cpu", status="started", steps=[], blockers=[])
    inputs = [json.loads(l) for l in (a.data / "train-inputs.jsonl").open(encoding="utf-8")]
    targets = {json.loads(l)["id"]: json.loads(l) for l in (a.data / "train-targets.jsonl").open(encoding="utf-8")}
    assert all(t["set"] == "train" for t in targets.values())
    ids = sorted(r["id"] for r in inputs)
    examples = {r["id"]: c2.prepare(r["id"], r["code"]) for r in inputs}
    labels = {u: c2.targets_for(examples[u], targets[u]) for u in ids}
    model = c2.CodeReader2(kernel, use_edges)
    log.update(parameters=c2.parameter_count(model), vocab_size=len(c2.VOCAB), train_rows=len(ids),
               unknown_tokens=sum(e.unknown for e in examples.values()))
    opt = torch.optim.AdamW(model.parameters(), lr=LR)

    by_len = sorted(ids, key=lambda u: len(examples[u].ids))
    with torch.no_grad():
        alone = model(c2.collate([examples[by_len[0]]]))
        mixed = model(c2.collate([examples[by_len[0]], examples[by_len[-1]]]))
        n = len(examples[by_len[0]].spans)
        log["masking_max_abs_difference"] = float(
            (alone["span_logits"][0, :n] - mixed["span_logits"][0, :n]).abs().max())

    # Pre-step gradient test: pair loss and span loss separately, into E and world_log_scale.
    bids = ids[:MICROBATCH]
    batch = c2.collate([examples[u] for u in bids], random.Random(0))
    state, edge = model.encode(batch)
    edge_raw = state["world_edge_weight"]
    out = model.heads(state, edge, batch)
    out["state"] = state
    span, pair, _ = c2.losses(out, batch, [labels[u] for u in bids])
    geo = dict(model.named_parameters())[GEOMETRY_PARAMETER]
    check = {}
    for name, loss in (("pair", pair), ("span", span)):
        g_e, g_g = torch.autograd.grad(loss, [edge_raw, geo], allow_unused=True, retain_graph=True)
        check[name] = dict(edge_gradient_norm=0.0 if g_e is None else float(g_e.norm()),
                           geometry_gradient_norm=0.0 if g_g is None else float(g_g.norm()))
    finite = all(bool(torch.isfinite(out[k]).all()) for k in ("span_logits", "type_logits", "log_src", "log_dst"))
    log["gradient_check"] = dict(check, finite_outputs=finite, geometry_parameter=GEOMETRY_PARAMETER)
    ok = finite and log["masking_max_abs_difference"] < 1e-4
    if use_edges:
        ok = ok and check["span"]["geometry_gradient_norm"] > 0 and check["pair"]["geometry_gradient_norm"] > 0
    if not ok:
        log["status"] = "blocked_before_training"
        log["blockers"].append("gradient, finiteness or masking check failed")
        (a.out / "train_log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
        raise SystemExit(2)
    del out, state, edge, edge_raw

    order_gen = torch.Generator().manual_seed(a.seed)
    alias_rng = random.Random(a.seed * 7 + 1)
    elapsed, step, order = 0.0, 0, []
    cpu0 = time.process_time()
    while step < MAX_UPDATES and elapsed < MAX_TRAIN_SECONDS:
        if len(order) < MICROBATCH:
            order = [ids[k] for k in torch.randperm(len(ids), generator=order_gen).tolist()]
        bids, order = order[:MICROBATCH], order[MICROBATCH:]
        t0 = time.monotonic()
        batch = c2.collate([examples[u] for u in bids], alias_rng)
        out = model(batch)
        span, pair, geo_loss = c2.losses(out, batch, [labels[u] for u in bids])
        supervised = span + pair
        total = supervised + GEOMETRY_WEIGHT * geo_loss
        rec = dict(step=step + 1, span=float(span), pair=float(pair), geometry=float(geo_loss),
                   supervised=float(supervised))
        if not all(math.isfinite(rec[k]) for k in ("span", "pair", "geometry")):
            log["status"] = "stopped_nonfinite"
            log["blockers"].append(f"nonfinite loss at step {step + 1}")
            break
        opt.zero_grad(set_to_none=True)
        total.backward()
        if step + 1 == 32:
            rec["geometry_gradient_norm"] = 0.0 if geo.grad is None else float(geo.grad.norm())
        opt.step()
        step += 1
        elapsed += time.monotonic() - t0
        rec["elapsed"] = elapsed
        log["steps"].append(rec)
        if step == 32:
            first = sum(r["supervised"] for r in log["steps"][:8]) / 8
            late = sum(r["supervised"] for r in log["steps"][24:32]) / 8
            log["check_32"] = dict(mean_supervised_1_8=first, mean_supervised_25_32=late, decreased=late < first,
                                   geometry_gradient_norm=rec["geometry_gradient_norm"])
            if not (late < first and math.isfinite(late)):
                log["status"] = "stopped_at_32"
                log["blockers"].append("step-32 health check failed")
                break
    if log["status"] == "started":
        log["status"] = "completed" if step >= MAX_UPDATES else "time_limit"
    s = log["steps"]
    log.update(updates=step, train_seconds=elapsed, train_cpu_seconds=time.process_time() - cpu0,
               peak_working_set_mib=peak_working_set_mib(),
               ce_initial_8=sum(r["supervised"] for r in s[:8]) / max(1, min(8, len(s))),
               ce_final_8=sum(r["supervised"] for r in s[-8:]) / max(1, min(8, len(s))))
    ckpt = a.out / "reader.pt"
    torch.save({"state_dict": model.state_dict(), "kernel": kernel, "use_edges": use_edges,
                "vocab": c2.VOCAB, "updates": step}, ckpt)
    log["checkpoint_sha256"] = hashlib.sha256(ckpt.read_bytes()).hexdigest()
    (a.out / "train_log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
    print(json.dumps({k: log[k] for k in ("arm", "seed", "status", "updates", "train_seconds",
                                          "ce_initial_8", "ce_final_8", "peak_working_set_mib")}))


if __name__ == "__main__":
    main()
