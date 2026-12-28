"""Bounded Seed 01 fit: groups 0-3 only, seed 21101, one arm, CPU FP32, AdamW 1e-3, microbatch 2."""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import math
import time
from pathlib import Path

import torch

import codereader as cr

SEED = 21101
LR = 1.0e-3
MICROBATCH = 2
MAX_UPDATES = 128
MAX_TRAIN_SECONDS = 600.0
GEOMETRY_WEIGHT = 0.1
GEOMETRY_PARAMETER = "substrate.world_log_scale"


def peak_working_set_mib():
    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_uint32), ("PageFaultCount", ctypes.c_uint32)] + [
            (n, ctypes.c_size_t) for n in ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                                           "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
                                           "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]
    c = Counters()
    c.cb = ctypes.sizeof(c)
    handle = ctypes.windll.kernel32.GetCurrentProcess()
    ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(handle), ctypes.byref(c), c.cb)
    return c.PeakWorkingSetSize / 2**20


def load(panel: Path):
    inputs = {}
    for line in (panel / "inputs.jsonl").open(encoding="utf-8"):
        row = json.loads(line)
        inputs[row["id"]] = row["code"]
    targets = {}
    for line in (panel / "targets.jsonl").open(encoding="utf-8"):
        row = json.loads(line)
        targets[row["id"]] = row
    return inputs, targets


def grad_norms(loss, model, tensors):
    named = dict(model.named_parameters())
    pointer = [p for n, p in named.items() if n.startswith("pointer.")]
    geo = named[GEOMETRY_PARAMETER]
    grads = torch.autograd.grad(loss, tensors + pointer + [geo], allow_unused=True, retain_graph=True)
    norm = lambda gs: math.sqrt(sum(float(g.norm()) ** 2 for g in gs if g is not None))
    return dict(edge=norm(grads[:len(tensors)]), pointer=norm(grads[len(tensors):-1]),
                geometry=0.0 if grads[-1] is None else float(grads[-1].norm()))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--panel", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.manual_seed(SEED)
    log = {"seed": SEED, "lr": LR, "microbatch": MICROBATCH, "max_updates": MAX_UPDATES,
           "max_train_seconds": MAX_TRAIN_SECONDS, "geometry_weight": GEOMETRY_WEIGHT,
           "dtype": "float32", "device": "cpu", "threads": [torch.get_num_threads(), 1],
           "torch": torch.__version__, "kernel": "identity", "variant": "ergt_identity code reader",
           "status": "started", "steps": [], "blockers": []}

    inputs, targets = load(args.panel)
    train_ids = sorted(uid for uid, t in targets.items() if t["group"] < 4)
    if len(train_ids) != 12:
        raise SystemExit("expected 12 training rows")
    vocab = cr.Vocab.fit([inputs[u] for u in train_ids])          # groups 0-3 only
    examples = {u: cr.prepare(u, inputs[u], vocab) for u in train_ids}
    labels = {u: cr.targets_for(examples[u], targets[u]) for u in train_ids}
    model = cr.CodeReader(len(vocab.symbols))
    log.update(parameters=cr.parameter_count(model), vocab_size=len(vocab.symbols),
               init="PyTorch default initialisation after torch.manual_seed(21101); fresh weights",
               train_rows=len(train_ids))
    opt = torch.optim.AdamW(model.parameters(), lr=LR)            # remaining AdamW defaults

    # Masking check: a row alone and padded inside a batch must give the same span logits.
    short, long_ = sorted(train_ids, key=lambda u: len(examples[u].ids))[0], \
        sorted(train_ids, key=lambda u: len(examples[u].ids))[-1]
    with torch.no_grad():
        alone = model(cr.collate([examples[short]]))
        mixed = model(cr.collate([examples[short], examples[long_]]))
        n = len(examples[short].spans)
        mask_diff = float((alone["span_logits"][0, :n] - mixed["span_logits"][0, :n]).abs().max())
    log["masking_max_abs_difference"] = mask_diff

    # Pre-step gradient test on a nontrivial training batch: pair CE alone, geometry penalty excluded.
    batch_ids = train_ids[:2]
    batch = cr.collate([examples[u] for u in batch_ids])
    out = model(batch)
    edge = out["state"]["world_edge_weight"]
    finite = all(bool(torch.isfinite(out[k]).all()) for k in ("span_logits", "type_logits", "log_src", "log_dst"))
    span, pair, geo = cr.losses(out, batch, [labels[u] for u in batch_ids])
    check = grad_norms(pair, model, [edge])
    # Control: the same loss with E detached before the pointer head.
    state = out["state"]
    detached = model.heads(state, edge.detach(), batch)
    detached["state"] = state
    _, pair_d, _ = cr.losses(detached, batch, [labels[u] for u in batch_ids])
    geo_param = dict(model.named_parameters())[GEOMETRY_PARAMETER]
    g_d = torch.autograd.grad(pair_d, [geo_param], allow_unused=True)[0]
    log["gradient_check"] = dict(pair_loss=float(pair), finite_outputs=finite,
                                 pair_only_edge_gradient_norm=check["edge"],
                                 pair_only_pointer_gradient_norm=check["pointer"],
                                 pair_only_geometry_gradient_norm=check["geometry"],
                                 geometry_parameter=GEOMETRY_PARAMETER,
                                 geometry_gradient_with_edge_detached=0.0 if g_d is None else float(g_d.norm()))
    ok = finite and check["edge"] > 0 and check["pointer"] > 0 and check["geometry"] > 0 and mask_diff < 1e-4
    if not ok:
        log["status"] = "blocked_before_training"
        log["blockers"].append("gradient, finiteness or masking check failed")
        (args.out / "train_log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
        raise SystemExit(2)
    del out, detached

    order_gen = torch.Generator().manual_seed(SEED)
    elapsed = 0.0
    cpu0 = time.process_time()
    step = 0
    order = []
    while step < MAX_UPDATES and elapsed < MAX_TRAIN_SECONDS:
        if not order:
            order = [train_ids[k] for k in torch.randperm(len(train_ids), generator=order_gen).tolist()]
        ids, order = order[:MICROBATCH], order[MICROBATCH:]
        t0 = time.monotonic()
        batch = cr.collate([examples[u] for u in ids])
        out = model(batch)
        span, pair, geo = cr.losses(out, batch, [labels[u] for u in ids])
        supervised = span + pair
        total = supervised + GEOMETRY_WEIGHT * geo
        record = dict(step=step + 1, ids=ids, span=float(span), pair=float(pair), geometry=float(geo),
                      supervised=float(supervised), total=float(total))
        if not all(math.isfinite(record[k]) for k in ("span", "pair", "geometry")):
            log["blockers"].append(f"nonfinite loss at step {step + 1}")
            log["status"] = "stopped_nonfinite"
            break
        if step + 1 == 32:
            record["task_geometry_gradient_norm"] = grad_norms(supervised, model, [])["geometry"]
        opt.zero_grad(set_to_none=True)
        total.backward()
        opt.step()
        step += 1
        elapsed += time.monotonic() - t0
        record["elapsed"] = elapsed
        log["steps"].append(record)
        if step == 32:
            first = sum(r["supervised"] for r in log["steps"][:8]) / 8
            late = sum(r["supervised"] for r in log["steps"][24:32]) / 8
            gnorm = record["task_geometry_gradient_norm"]
            log["check_32"] = dict(mean_supervised_1_8=first, mean_supervised_25_32=late,
                                   decreased=late < first, task_geometry_gradient_norm=gnorm)
            if not (late < first and gnorm > 0 and math.isfinite(late)):
                log["status"] = "stopped_at_32"
                log["blockers"].append("step-32 health check failed")
                break
    else:
        pass
    if log["status"] == "started":
        log["status"] = "completed" if step >= MAX_UPDATES else "time_limit"
    log.update(updates=step, train_seconds=elapsed, train_cpu_seconds=time.process_time() - cpu0,
               peak_working_set_mib=peak_working_set_mib())
    steps = log["steps"]
    if steps:
        log["ce_initial_8"] = sum(r["supervised"] for r in steps[:8]) / min(8, len(steps))
        log["ce_final_8"] = sum(r["supervised"] for r in steps[-8:]) / min(8, len(steps))
    ckpt = args.out / "reader.pt"
    torch.save({"state_dict": model.state_dict(), "vocab": vocab.symbols, "hidden": 64,
                "sparse_top_k": 16, "updates": step}, ckpt)
    log["checkpoint_sha256"] = hashlib.sha256(ckpt.read_bytes()).hexdigest()
    (args.out / "train_log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
    print(json.dumps({k: log[k] for k in ("status", "updates", "train_seconds", "parameters",
                                          "ce_initial_8", "ce_final_8", "peak_working_set_mib") if k in log}))


if __name__ == "__main__":
    main()
