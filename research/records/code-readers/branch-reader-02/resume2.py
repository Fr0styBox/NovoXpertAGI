"""Restart of run_all2 after the host memory guard stopped it (work/branch02/progress.log). Frozen files unchanged.
Gates are not repeated: the same gates.json is read. Session total stays under 60 minutes, 17 already used."""
import hashlib, subprocess, sys, time, traceback
import run_all2 as R
from lock import compute_lock, L
for _ in range(1200):                                  # Agent A may hold the lock for a short check
    if not L.exists(): break
    time.sleep(1)
H = R.HERE
for l in (H / 'FROZEN.sha256').read_text().split('\n'):
    if not l: continue
    h, n = l.split('  '); f = next(p for p in (H / n, H / 'eval' / n, H.parents[1] / 'plans' / n) if p.exists())
    assert hashlib.sha256(f.read_bytes()).hexdigest() == h, n
R.log(f'{R.now()} RESTART after exit 127: host free memory fell below the 2 GiB guard. Frozen hashes match, E-22401 starts from step 0')
R.gates2.main = lambda: None
real, T0, last = R.fit, time.monotonic(), [0.0]
def fit(*a, **k):
    if 17 * 60 + time.monotonic() - T0 + last[0] > 60 * 60:
        R.log(f'{R.now()} not started {a[0]}-{a[1]}: 60 minute session ceiling'); return 'session ceiling'
    t = time.monotonic(); r = real(*a, **k); last[0] = time.monotonic() - t; return r
R.fit = fit
if __name__ == '__main__':
    keep = (H / 'FROZEN.sha256').read_bytes()
    with compute_lock('branch reader 02, restarted'):
        try: R.go()
        except Exception: R.log(traceback.format_exc())
    if (H / 'FROZEN.sha256').read_bytes() != keep: (H / 'FROZEN-resume.sha256').write_bytes((H / 'FROZEN.sha256').read_bytes()); (H / 'FROZEN.sha256').write_bytes(keep)
    r = subprocess.run([sys.executable, '-B', str(H / 'score2.py')], capture_output=True, text=True); R.log(r.stdout + r.stderr[-1500:]); R.log(f'{R.now()} ALL DONE')
