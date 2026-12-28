"""c = mean nonzero entry of E's edge tensor on the first batch of seed 22301 at initialisation; frozen."""
import json, torch
from train_branch import build, alias_rng, BATCH
from branch_reader import make_batch
from gen_branch import HERE, train_stream
batch, spans, _ = make_batch(train_stream(BATCH), alias_rng(22301))
with torch.no_grad(): e = build('E', 22301).train()(batch, spans)['edge']
v, n = batch['valid'], e.size(-1)
off = (~torch.eye(n, dtype=torch.bool))[None, None] & v[:, None, :, None] & v[:, None, None, :]
eo = e * off
r = dict(c=float(e[e != 0].mean()), nonzero=int((e != 0).sum()), offdiag_mean=float(eo[eo != 0].mean()),
         offdiag_nonzero=int((eo != 0).sum()), row_sum_mean=float(eo.sum(-1)[v[:, None].expand(-1, e.size(1), -1)].mean()))
json.dump(r, open(HERE / 'order_c.json', 'w'), indent=1); print(r)
