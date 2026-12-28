"""BranchReader: CodeReader2 encoder state h, given endpoints, small pair head. Arms E / N / D differ
only in the edge tensor that enters h."""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]) + '/shared-code')
import torch
import torch.nn.functional as F
from torch import nn
import codereader2 as c2
from gen_branch2 import token_spans

cr = c2.cr
WINDOW = c2.WINDOW
CLASSES = (-1, 0, 1)      # main head index -> label


class BranchReader(nn.Module):
    def __init__(self, mode, order_c=None):
        super().__init__()
        assert mode in 'END' and (mode != 'D' or order_c is not None)
        base = c2.CodeReader2('identity', True)
        self.mode, self.order_c = mode, order_c
        self.substrate, self.local, self.edge_ctx, self.norm = base.substrate, base.local, base.edge_ctx, base.norm
        hidden = self.norm.normalized_shape[0]
        self.main = nn.Sequential(nn.Linear(3 * hidden, 128), nn.SiLU(), nn.Linear(128, 3))
        self.aux_x, self.aux_y = nn.Linear(hidden, 2), nn.Linear(hidden, 3)

    def edge(self, state, valid):
        e = state['world_edge_weight']
        if self.mode == 'E':
            return e
        if self.mode == 'N':
            return torch.zeros_like(e)
        n = valid.size(1)
        low = torch.ones(n, n, dtype=torch.bool).tril(-1)       # j < i
        ok = low[None, None] & valid[:, None, :, None] & valid[:, None, None, :]
        return self.order_c * ok.to(e.dtype).expand_as(e)

    def encode(self, batch):
        state = self.substrate(batch['tokens'], batch['valid'], identity_fibre=batch['fibre'],
                               intervention='full', intervention_seed=0)
        return state, self.edge(state, batch['valid'])

    def context(self, state, edge, batch):
        # exactly CodeReader2.heads, lines "psi ... h = h * valid"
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
        return h * valid[..., None]

    def forward(self, batch, spans):
        state, edge = self.encode(batch)
        h = self.context(state, edge, batch)
        x, y = [torch.stack([h[b, s[k][0]:s[k][1]].mean(0) for b, s in enumerate(spans)]) for k in (0, 1)]
        return dict(main=self.main(torch.cat([x, y, x * y], -1)), x=self.aux_x(x), y=self.aux_y(y),
                    state=state, edge=edge, h=h, px=x, py=y)


def make_batch(rows, rng=None):
    ex = [c2.prepare(r['id'], r['code']) for r in rows]
    return c2.collate(ex, rng), [token_spans(r, e) for r, e in zip(rows, ex)], ex


def loss_of(out, batch, rows):
    m = F.cross_entropy(out['main'], torch.tensor([CLASSES.index(r['label']) for r in rows]))
    x = F.cross_entropy(out['x'], torch.tensor([r['x'] for r in rows]))
    y = F.cross_entropy(out['y'], torch.tensor([r['y'] for r in rows]))
    g = cr.geometry_penalty(out['state'], batch['valid']).mean()
    return m + 0.5 * x + 0.5 * y + 0.1 * g, dict(main=float(m), x=float(x), y=float(y), geometry=float(g))
