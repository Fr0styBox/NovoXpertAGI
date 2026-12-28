import hashlib, json, subprocess, sys, time, traceback
from lock import compute_lock
from train_branch2 import HERE, PANELS, fit, now
import gates2
def log(s):
    with open(HERE / 'progress.log', 'a') as f: f.write(s + '\n')
def go():
    log(f'{now()} gates'); gates2.main(); G = json.load(open(HERE / 'gates.json'))
    ok = {g: G[g]['passed'] for g in ('G1', 'G2', 'G3', 'G4')}; log(f"{now()} {ok} stop {G['C1']['stop']} {G['seconds']:.0f}s")
    if not all(ok.values()) or G['C1']['stop']: return log('STOP: gate')
    files = sorted(HERE.glob('*.py')) + sorted((HERE / 'eval').glob('*')) + [HERE / 'order_c.json', HERE / 'gates.json'] + sorted((HERE.parents[1] / 'plans').glob('BRANCH-READER-02*'))
    (HERE / 'FROZEN.sha256').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n' for f in files))
    T0, steps, last = time.monotonic(), [350], 0.0
    def at40(s):
        pj = {n: 4 * (n * s + 96 * s) / 60 for n in (350, 300)}
        steps[0] = 350 if pj[350] <= 38 else 300
        log(f'{now()} {s:.2f} s/step, projections {pj}, steps {steps[0]}'); return steps[0]
    for n, (mode, seed) in enumerate((('E', 22401), ('D', 22401), ('E', 22402), ('D', 22402))):
        used = time.monotonic() - T0
        if used + last > 41 * 60: log(f'{now()} not started {mode}-{seed}: budget, {used/60:.1f} min used'); continue
        t = time.monotonic(); st = fit(mode, seed, steps[0], log, at40 if n == 0 else None, budget=13 * 60); last = time.monotonic() - t
        if st != 'completed': return log(f'STOP: {st}')
        if n == 0:
            P = {r['id']: r['main'] for r in map(json.loads, open(HERE / 'runs/E-22401/pred-near.jsonl'))}
            g = [x for x in map(json.loads, open(HERE / 'eval/near-gold.jsonl')) if x['type'] == 'octet']
            a = 100 * sum(P[x['id']] == x['label'] for x in g) / len(g); log(f'{now()} validity E-22401 near {a:.1f}')
            if a < 90: return log('STOP: undertrained')
    log(f'{now()} fits took {(time.monotonic()-T0)/60:.1f} min')
if __name__ == '__main__':
    with compute_lock('branch reader 02'):
        try: go()
        except Exception: log(traceback.format_exc())
    r = subprocess.run([sys.executable, '-B', str(HERE / 'score2.py')], capture_output=True, text=True); log(r.stdout + r.stderr[-1500:]); log(f'{now()} ALL DONE')
