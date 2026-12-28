"""Shared compute lock, <LOCAL>/COMPUTE.lock. Copy of work/branch02/lock.py with two additions: the path is a
parameter (dry run), and a marker of a dead process of THIS job is cleared, because the memory guard kills
without running `finally`. A marker of any other job is never touched."""
import ctypes, json, os, socket, time
from contextlib import contextmanager
from pathlib import Path
L = Path('<LOCAL>/COMPUTE.lock')
JOB = 'branch reader 03'


def alive(pid):
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.OpenProcess.restype = ctypes.c_void_p
    h = k.OpenProcess(0x1000, False, int(pid))
    if not h:
        return ctypes.get_last_error() == 5          # access denied: it exists
    code = ctypes.c_ulong()
    k.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(code))
    k.CloseHandle(ctypes.c_void_p(h))
    return code.value == 259


def clear_own_stale(path=L):
    if not path.exists():
        return False
    files = list(path.iterdir())
    if len(files) != 1 or not files[0].name.startswith('agent-b-'):
        return False
    d = json.loads(files[0].read_text())
    if not str(d.get('job', '')).startswith(JOB) or d.get('host') != socket.gethostname() or alive(d['pid']):
        return False
    files[0].unlink()
    path.rmdir()
    return True


@contextmanager
def compute_lock(what, path=L, wait=0):
    end = time.monotonic() + wait
    while True:
        clear_own_stale(path)
        try:
            path.mkdir(exist_ok=False)
            break
        except FileExistsError:
            if time.monotonic() >= end:
                raise
            time.sleep(.2)                   # other queues release the lock only briefly between their jobs
    me = path / f'agent-b-{os.getpid()}.json'
    try:
        me.write_text(json.dumps(dict(role='B', job=what, host=socket.gethostname(), pid=os.getpid(),
                                      started=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))))
        yield
    finally:
        me.unlink(missing_ok=True)
        path.rmdir()
