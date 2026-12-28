"""Six fits in the preregistered order, one at a time. A1: no fit starts after 15:10Z, all stops by 15:20Z."""
import subprocess, sys, time
from train_branch import HERE, fit, now
T0, FIT_MIN = time.monotonic(), 6.6
def log(s):
    with open(HERE / 'progress.log', 'a') as f: f.write(s + '\n')
    print(s, flush=True)
for mode, seed in (('E', 22301), ('N', 22301), ('E', 22302), ('N', 22302), ('D', 22301)):   # D-22302 dropped (drop 2)
    if now() >= '15:10:00Z':
        log(f'{now()} not started {mode}-{seed}'); continue
    used = 5.5 + (time.monotonic() - T0) / 60        # minutes, 5.5 already spent on gates and timing
    if used + FIT_MIN > 40:
        log(f'{now()} not started {mode}-{seed}: 40 min compute ceiling ({used:.1f} used)'); continue
    fit(mode, seed, log, panels=('near', 'far', 'decoy'), seen=False)   # kind, fill, seen24 dropped (drop 1)
subprocess.run([sys.executable, '-B', str(HERE / 'score_branch.py')], check=True)
log(f'{now()} ALL DONE')
