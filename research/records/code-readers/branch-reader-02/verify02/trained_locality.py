"""Amendment 3 item 2: G3 on trained models. Edges zeroed after training, one-token edits, pooled states."""
import random, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]) + '')
import torch
from train_branch2 import HERE, load_inputs, build, make_batch, c2
torch.set_num_threads(2)
for run in sys.argv[1:]:
    mode, seed = run.split('-'); m = build(mode, int(seed)); m.load_state_dict(torch.load(HERE / f'runs/{run}/model.pt')); m.eval(); m.mode = 'N'
    rg, out, inn, n = random.Random(5), 0.0, 0.0, 0
    with torch.no_grad():
        for r in load_inputs('far')[:4] + load_inputs('novel')[:4]:
            b, sp, ex = make_batch([r]); a, z = sp[0][1]; ts = list(range(0, len(ex[0].ids), 5)) + [a - 1, z]
            big = {k: v.repeat(len(ts), *[1] * (v.dim() - 1)) for k, v in b.items() if torch.is_tensor(v)}
            for q, t in enumerate(ts):
                big['tokens'][q, t] = rg.choice([i for i in range(2, len(c2.VOCAB)) if i != int(b['tokens'][0, t])])
                big['fibre'][q, t] = torch.tensor(c2.identity_fibre(f'[alias_{rg.randrange(10**5)}]'))
            d = (m({**b, **big}, sp * len(ts))['py'] - m(b, sp)['py']).abs().amax(-1).tolist()
            for t, v in zip(ts, d):
                if t < a - 3 or t > z + 2: out = max(out, v); n += 1
                else: inn = max(inn, v)
    print(run, 'max change outside window', out, 'inside', inn, 'probes', n, flush=True)
