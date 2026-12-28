"""Code-only prediction for Seed 02: intact, permuted-edge and restored runs of one frozen reader.

Reads `eval-inputs.jsonl` (id, code) and the checkpoint only. Never reads targets or set labels.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import torch

import codereader2 as c2

DISTURB_SEED = 22102


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--inputs", type=Path, required=True)
    cli.add_argument("--checkpoint", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    a = cli.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    blob = torch.load(a.checkpoint, map_location="cpu", weights_only=True)
    assert list(blob["vocab"]) == c2.VOCAB
    model = c2.CodeReader2(blob["kernel"], blob["use_edges"])
    model.load_state_dict(blob["state_dict"], strict=True)
    model.eval()
    rows = [json.loads(l) for l in a.inputs.open(encoding="utf-8")]
    examples, refused = [], {}
    for r in rows:
        if set(r) != {"id", "code"}:
            raise SystemExit("inputs must hold only id and code")
        try:
            examples.append(c2.prepare(r["id"], r["code"]))
        except c2.Unsupported as exc:
            refused[r["id"]] = str(exc)
    results, timing, change, scores = {}, {}, {}, []
    for arm, permute in (("intact", False), ("disturbed", True), ("restored", False)):
        t0 = time.monotonic()
        preds = []
        for k in range(0, len(examples), 4):
            chunk = examples[k:k + 4]
            batch = c2.collate(chunk)
            perm = c2.permutation_for(chunk, DISTURB_SEED) if permute else None
            with torch.no_grad():
                out = model(batch, permutation=perm)
            p, raw = c2.decode(out, chunk)
            preds += p
            if arm == 'intact':
                scores += raw
            if arm == "disturbed":
                with torch.no_grad():
                    ref = model(batch)
                for b, e in enumerate(chunk):
                    n = len(e.spans)
                    change[e.uid] = float((ref["span_logits"][b, :n] - out["span_logits"][b, :n]).abs().max())
        preds += [{"id": u, "abstain": True} for u in refused]
        timing[arm] = time.monotonic() - t0
        results[arm] = preds
        with (a.out / f"{arm}.jsonl").open("x", encoding="utf-8", newline="\n") as f:
            for p in preds:
                f.write(json.dumps(p, sort_keys=True, separators=(",", ":")) + "\n")
    with (a.out / 'raw-scores.jsonl').open('x', encoding='utf-8', newline='\n') as f:
        for r in scores:
            f.write(json.dumps(r, separators=(',', ':')) + '\n')
    summary = dict(rows=len(rows), refused=refused, seconds=timing, disturb_seed=DISTURB_SEED,
                   restored_identical=results["intact"] == results["restored"],
                   span_logit_max_abs_change=change)
    (a.out / "predict_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(dict(rows=len(rows), refused=len(refused), restored_identical=summary["restored_identical"])))


if __name__ == "__main__":
    main()
