"""Shape and gradient smoke test: at most 3 optimiser steps per arm on a throwaway seed. No model is saved."""
import json, time
import torch
from gen_branch3 import train_stream
from train_branch3 import BATCH, HERE, build, make_batch, loss_of, load_inputs, predict, random
from lock import compute_lock, JOB
from spent import Ledger
with compute_lock(JOB + ' smoke test'), Ledger(HERE / 'spent.json').timed('smoke3.py') as tick:
    rows = train_stream(3 * BATCH, seed=99001)
    for arm in ('E', 'D', 'E-sup'):
        m = build(arm, 99002)
        opt, rng, ts, q = torch.optim.AdamW(m.parameters(), lr=1e-3), random.Random(1), [], []
        m.train()
        for k in range(3):
            t = time.monotonic()
            rs = rows[k * BATCH:(k + 1) * BATCH]
            b, sp, ex = make_batch(rs, rng)
            total, parts = loss_of(m(b, sp), b, rs, sp, ex, arm == 'E-sup')
            opt.zero_grad(set_to_none=True)
            total.backward()
            none = [n for n, p in m.named_parameters() if p.grad is None]
            bad = [n for n, p in m.named_parameters() if p.grad is not None and not torch.isfinite(p.grad).all()]
            opt.step()
            ts.append(round(time.monotonic() - t, 2))
            q.append({a: round(v, 3) for a, v in parts.items()})
        g = m.edge_ctx.weight.grad.norm().item(), m.substrate.world_log_scale.grad
        print(arm, 'seconds', ts, 'losses', q, 'non-finite', bad, 'without gradient', len(none), 'edge_ctx grad', round(g[0], 4), 'geometry scale grad', None if g[1] is None else round(g[1].norm().item(), 6), flush=True)
        tick()
    t = time.monotonic()
    r = predict(m, load_inputs('extra')[:16])
    print('16 extra rows', round(time.monotonic() - t, 2), 's', r[0], 'peak memory MB', end=' ')
    import ctypes
    from ctypes import wintypes as W
    class C(ctypes.Structure): _fields_ = [('cb', W.DWORD), ('pf', W.DWORD)] + [(f'f{i}', ctypes.c_size_t) for i in range(8)]
    c = C(); c.cb = ctypes.sizeof(c); K = ctypes.WinDLL('kernel32'); K.GetCurrentProcess.restype = W.HANDLE
    K.K32GetProcessMemoryInfo.argtypes = [W.HANDLE, ctypes.POINTER(C), W.DWORD]; K.K32GetProcessMemoryInfo(K.GetCurrentProcess(), ctypes.byref(c), c.cb)
    print('working set', c.f0 >> 20, 'commit', c.f7 >> 20)
