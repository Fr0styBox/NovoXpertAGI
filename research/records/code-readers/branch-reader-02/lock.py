"""Shared compute lock, <LOCAL>/COMPUTE.lock (00-START.md). Only the owner removes its own marker."""
import json, os, socket, time
from contextlib import contextmanager
from pathlib import Path
L = Path(os.environ.get('NX_LOCK') or Path(__import__('tempfile').gettempdir()) / 'NX-COMPUTE.lock')


@contextmanager
def compute_lock(what):
    L.mkdir(exist_ok=False)
    me = L / f'agent-b-{os.getpid()}.json'
    try:
        me.write_text(json.dumps(dict(role='B', job=what, host=socket.gethostname(), pid=os.getpid(),
                                      started=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))))
        yield
    finally:
        me.unlink(missing_ok=True)
        L.rmdir()
