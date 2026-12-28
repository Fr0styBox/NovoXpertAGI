"""Checkpoint and resume logic of train_branch3.train with a five-parameter stand-in for the reader. No ERGT step is taken."""
import tempfile
from pathlib import Path
import torch
import train_branch3 as T


class Tiny(torch.nn.Module):
    def __init__(self):
        super().__init__()
        torch.manual_seed(5)
        self.l = torch.nn.Linear(4, 1)
        self.substrate = type('S', (), dict(world_log_scale=self.l.weight))()

    def forward(self, batch, spans):
        return dict(main=torch.cat([self.l(batch)] * 3, -1), v=self.l(batch))


T.make_batch = lambda rs, rng: (torch.tensor([[rng.random(), r['a'], torch.rand(()).item(), 1.0] for r in rs]), None, None)
T.loss_of = lambda out, b, rs, *a: ((out['v'] - b[:, :1] * 3).square().mean(), dict(main=0.0))
T.CHECK_EVERY = 10
rows = [dict(a=i % 7 / 7, label=0) for i in range(8 * 40)]
quiet = lambda s: None


def run(stop=None, d=None):
    m = Tiny()
    torch.manual_seed(9)
    if stop:                                            # killed at an arbitrary step, after the last checkpoint
        n = [0]

        def tick():
            n[0] += 5
            if n[0] >= stop:
                raise KeyboardInterrupt
        try:
            T.train(m, 'E', 3, 40, rows, quiet, tick=tick, ckpt=d)
        except KeyboardInterrupt:
            pass
        m = Tiny()
    h, s = T.train(m, 'E', 3, 40, rows, quiet, ckpt=d)
    return m, h, s


with tempfile.TemporaryDirectory() as t:
    a, ha, _ = run()
    b, hb, s = run(25, Path(t) / 'state.pt')
    assert s == 'completed' and len(ha) == len(hb) == 40 and [h['step'] for h in hb] == list(range(1, 41))
    assert all(torch.equal(x, y) for x, y in zip(a.state_dict().values(), b.state_dict().values())) and [h['total'] for h in ha] == [h['total'] for h in hb]
    m, h, s = Tiny(), *T.train(Tiny(), 'E', 3, 40, rows, quiet, budget=-1, ckpt=Path(t) / 'none.pt')
    assert s == 'out of budget' and h == []
print('resume test passed: identical weights and losses after a kill at step 25')
