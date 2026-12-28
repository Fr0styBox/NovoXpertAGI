"""Branch Reader 03 driver.
  python -B run_all3.py             take the lock, run the fits in the registered order, score. Safe to repeat after a stop.
  python -B run_all3.py --dry-run   order, stop, budget and resume logic with stub fits and a temporary folder. No torch, no lock.
  python -B run_all3.py --freeze    write FROZEN.sha256 (for the reviewer). A real run refuses to start without a matching file."""
import ctypes, hashlib, json, os, subprocess, sys, time, traceback
from pathlib import Path
from lock import compute_lock, JOB
from score3 import RUNS
from spent import Ledger, replace

H = Path(__file__).resolve().parent
CEILING = 150 * 60          # raised from 58 on 24 December 2026 by the owner, before any result (PLAN.md)
E1, D1, E2, SUP = RUNS
STEPS, STEP_S, EVAL_S, SMALL_EVAL_S = 700, 1.25, 130.0, 95.0      # used before a fit has been measured


class Driver:
    """fit(run, budget, groups, tick) -> status; accuracy(run, groups) -> {near, inter, extra}; both injected."""
    def __init__(self, folder, fit, accuracy, log):
        self.dir, self.fit, self.accuracy, self.log = Path(folder), fit, accuracy, log
        self.led = Ledger(self.dir / 'spent.json')
        f = self.dir / 'state.json'
        self.st = json.loads(f.read_text()) if f.exists() else dict(done={}, groups=None, step_s=None, eval_s=None, stopped=None)

    def save(self):
        tmp = self.dir / 'state.tmp'
        tmp.write_text(json.dumps(self.st, indent=1))
        replace(tmp, self.dir / 'state.json')

    def steps_done(self, run):
        f = self.dir / 'runs' / run / 'progress.json'
        return json.loads(f.read_text())['steps'] if f.exists() else 0

    def need(self, run, groups):
        s = self.st['step_s'] or STEP_S
        ev = self.st['eval_s'] or EVAL_S
        if groups == 16:
            ev *= SMALL_EVAL_S / EVAL_S
        return (STEPS - self.steps_done(run)) * s + ev

    def start(self, run):
        """runs one fit if it fits under the ceiling; returns True if it completed"""
        if self.st['done'].get(run) == 'completed':
            self.log(f'{run} already completed, skipped')
            return True
        if run in self.st['done']:
            self.log(f'{run} ended before with status {self.st["done"][run]}, not repeated')
            return False
        used = self.led.total()
        if self.st['groups'] is None and used + self.need(run, None) > CEILING >= used + self.need(run, 16):   # only if the cut helps
            self.st['groups'] = 16
            self.save()
            self.log(f'budget: test panels cut to 16 groups before {run}')
        need = self.need(run, self.st['groups'])
        if used + need > CEILING:
            self.log(f'NOT STARTED {run}: {used/60:.1f} min spent + {need/60:.1f} needed > {CEILING/60:.0f}')
            return False
        self.log(f'start {run}: {used/60:.1f} min spent, {need/60:.1f} needed')
        ev = need - (STEPS - self.steps_done(run)) * (self.st['step_s'] or STEP_S)
        with self.led.timed(run) as tick:
            status, info = self.fit(run, CEILING - used - ev, self.st['groups'], tick)
        if status == 'out of budget':
            status = 'out of budget, incomplete'
        self.st['done'][run] = status
        if status == 'completed':
            self.st.update(step_s=info['step_s'], eval_s=info['eval_s'] * (1 if self.st['groups'] is None else EVAL_S / SMALL_EVAL_S))
        self.save()
        self.log(f'end {run}: {status}, {self.led.total()/60:.1f} min spent in total')
        return status == 'completed'

    def go(self):
        order = []
        if self.start(E1):
            a = self.accuracy(E1, self.st['groups'])
            self.log(f'{E1} accuracy {a}')
            if a['near'] < 90:
                self.start(SUP)                 # diagnostic only, reviewer decision before the freeze (PLAN.md)
                return self.stop('E near below 90: not trainable at this budget')
        else:
            return self.stop(f'{E1} not completed')
        if not self.start(D1):
            return self.stop(f'{D1} not completed')
        a = self.accuracy(E1, self.st['groups'])
        # the choice is fixed once, so that a resumed run cannot change it
        third = self.st.setdefault('third', E2 if max(a['inter'], a['extra']) >= 75 else SUP)
        self.save()
        self.log(f'third fit: {third}')
        if not self.start(third):
            return self.stop(f'{third} not completed')
        self.stop('all registered fits done')

    def stop(self, why):
        self.st['stopped'] = why
        self.save()
        self.log(f'STOP: {why}')


# ---------------------------------------------------------------- real run
SKIP = {'FROZEN.sha256', 'spent.json', 'state.json', 'progress.log', 'results.json'}


def frozen_files():
    # logs of the preparation are not inputs of the run
    fs = [f for f in sorted(H.glob('*')) if f.is_file() and f.name not in SKIP and f.suffix in ('.py', '.json', '.md')]
    return fs + sorted((H / 'eval').glob('*')) + sorted((H.parents[1] / 'plans').glob('BRANCH-READER-03*'))


def key(f):
    return f.relative_to(H.parents[1]).as_posix()


def digest():
    return ''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {key(f)}\n' for f in frozen_files())


def free_gb():
    class M(ctypes.Structure):
        _fields_ = [('n', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(f'f{i}', ctypes.c_ulonglong) for i in range(7)]
    m = M()
    m.n = ctypes.sizeof(M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.f1 / 2 ** 30


def real():
    def log(s):
        line = f"{time.strftime('%Y-%m-%d %H:%M:%SZ', time.gmtime())} {s}"
        print(line, flush=True)
        with open(H / 'progress.log', 'a') as f:
            f.write(line + '\n')
    fz = H / 'FROZEN.sha256'
    if not fz.exists() or fz.read_text() != digest():
        return log('REFUSED: FROZEN.sha256 is missing or does not match the files')
    if not json.load(open(H / 'gates.json'))['all_passed']:
        return log('REFUSED: a gate has not passed')
    if free_gb() < 3.5:
        return log(f'REFUSED: only {free_gb():.1f} GB of memory free, 3.5 needed to stay clear of the watchdog')
    try:
        with compute_lock(JOB, wait=3600):
            t0 = time.monotonic()
            import train_branch3 as T, score3
            gold = score3.load_gold(H / 'eval')

            def fit(run, budget, groups, tick):
                out = H / 'runs' / run

                st = T.fit(run, log, budget - 10, tick, groups)
                L = json.load(open(out / 'train_log.json')) if (out / 'train_log.json').exists() else {}
                return st, dict(step_s=L.get('train_seconds', 0) / max(L.get('steps_done', 1), 1), eval_s=L.get('eval_seconds', 0))

            def accuracy(run, groups):
                return {p: score3.panel(gold[p], score3.rd(H / 'runs' / run / f'pred-{p}.jsonl'), None if p == 'near' else groups)['accuracy'] for p in T.PANELS}
            dr = Driver(H, fit, accuracy, log)
            dr.led.add('start-up, imports', time.monotonic() - t0)
            dr.go()
    except Exception:
        log(traceback.format_exc())
    if (H / 'runs' / E1 / 'train_log.json').exists():
        r = subprocess.run([sys.executable, '-B', str(H / 'score3.py')], capture_output=True, text=True)
        log(r.stdout + r.stderr[-1500:])
    log('ALL DONE')


# ---------------------------------------------------------------- dry run
def dry():
    global CEILING
    CEILING = 58 * 60                       # the scenarios below were written for this ceiling
    import tempfile

    def world(folder, acc, step_s=1.17, eval_s=110, fail=None, kill=None, spent=500):
        """stub fits: a fit costs steps x step_s + eval_s virtual seconds; kill=(run, step) stops it like the watchdog"""
        calls, lines = [], []
        folder = Path(folder)
        if not (folder / 'spent.json').exists():
            Ledger(folder / 'spent.json').add('preparation', spent)

        def fit(run, budget, groups, tick):
            calls.append(run)
            pf = folder / 'runs' / run / 'progress.json'
            pf.parent.mkdir(parents=True, exist_ok=True)
            at = json.loads(pf.read_text())['steps'] if pf.exists() else 0
            led = dr.led.d['entries'][-1]
            if kill and kill[0] == run and at == 0:
                pf.write_text(json.dumps(dict(steps=kill[1] // 50 * 50)))
                led['seconds'] = kill[1] * step_s
                dr.led.save()
                raise KeyboardInterrupt                       # nothing after this line runs, as after a kill
            if (STEPS - at) * step_s > budget:
                dr.led.add(run + ' virtual', budget)
                return 'out of budget', {}
            dr.led.add(run + ' virtual', (STEPS - at) * step_s + eval_s * (1 if groups is None else .75))
            if fail == run:
                return 'nonfinite', {}
            return 'completed', dict(step_s=step_s, eval_s=eval_s * (1 if groups is None else .75))
        dr = Driver(folder, fit, lambda run, groups: acc, lines.append)
        return dr, calls, lines

    good, mid, low, bad = ({'near': 95, 'inter': 80, 'extra': 50}, {'near': 95, 'inter': 74.9, 'extra': 70},
                           {'near': 90, 'inter': 40, 'extra': 30}, {'near': 89.9, 'inter': 90, 'extra': 90})
    tests = [('E good on inter', dict(acc=good), [E1, D1, E2], 'all registered fits done', None),
             ('E below 75', dict(acc=mid), [E1, D1, SUP], 'all registered fits done', None),
             ('near exactly 90, tests low', dict(acc=low), [E1, D1, SUP], 'all registered fits done', None),
             ('near 89.9', dict(acc=bad), [E1, SUP], 'E near below 90', None),
             ('near 89.9, no time for E-sup', dict(acc=bad, spent=2300), [E1], 'E near below 90', None),
             ('nonfinite E', dict(acc=good, fail=E1), [E1], f'{E1} not completed', None),
             ('nonfinite D', dict(acc=good, fail=D1), [E1, D1], f'{D1} not completed', None),
             ('panels cut before fit 3', dict(acc=good, spent=705), [E1, D1, E2], 'all registered fits done', 16),
             ('no time for fit 3', dict(acc=good, spent=900), [E1, D1], f'{E2} not completed', None),
             ('slow machine', dict(acc=good, step_s=2.0, spent=300), [E1, D1], f'{E2} not completed', None),
             ('ceiling already used', dict(acc=good, spent=3000), [], f'{E1} not completed', None)]
    ok = True
    for name, kw, want, why, groups in tests:
        with tempfile.TemporaryDirectory() as t:
            dr, calls, lines = world(t, **kw)
            dr.go()
            good_ = calls == want and dr.st['stopped'].startswith(why) and dr.st['groups'] == groups and dr.led.total() <= CEILING
            n = len(calls)
            dr2, calls2, _ = world(t, **kw)                  # a second start repeats nothing and spends nothing
            before = dr2.led.total()
            dr2.go()
            good_ &= calls2 == [] and dr2.led.total() == before and dr2.st['stopped'] == dr.st['stopped']
            ok &= good_
            print('ok  ' if good_ else 'FAIL', name, '|', ' '.join(calls) or 'no fit', '|', dr.st['stopped'], '|', f"{dr.led.total()/60:.1f} min", '| groups', dr.st['groups'] or 24)
            if not good_:
                print('\n'.join(lines), calls2)
    for name, killed, want2 in (('killed in D at step 410, resumed', D1, [D1, SUP]), ('killed in E at step 60, resumed', E1, [E1, D1, SUP])):
        with tempfile.TemporaryDirectory() as t:
            step = 410 if killed == D1 else 60
            dr, calls, _ = world(t, acc=low, kill=(killed, step), spent=200)
            real_exit = dr.led.save
            try:
                dr.go()
            except KeyboardInterrupt:
                pass
            d = json.loads((Path(t) / 'spent.json').read_text())   # a real kill leaves the entry open: restore that
            d['entries'][-1].update(open=True, seconds=step * 1.17)
            (Path(t) / 'spent.json').write_text(json.dumps(d))
            was = sum(e['seconds'] for e in d['entries'])
            dr2, calls2, lines = world(t, acc=low, spent=200)
            charged = dr2.led.total()
            dr2.go()
            good_ = calls2 == want2 and abs(charged - was - 30) < 1 and dr2.led.total() > charged and dr2.led.total() <= CEILING
            ok &= good_
            print('ok  ' if good_ else 'FAIL', name, '|', ' '.join(calls), '->', ' '.join(calls2), '|', dr2.st['stopped'], '|', f"{was/60:.1f} min kept, {dr2.led.total()/60:.1f} at the end")
            if not good_:
                print('\n'.join(lines))
    print('DRY RUN', 'PASSED' if ok else 'FAILED')
    return ok


if __name__ == '__main__':
    if '--dry-run' in sys.argv:
        sys.exit(0 if dry() else 1)
    elif '--freeze' in sys.argv:
        (H / 'FROZEN.sha256').write_text(digest())
        print(digest())
    else:
        real()
