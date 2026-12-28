"""Ledger of compute seconds, spent.json. The total never goes down; an interrupted entry keeps its last heartbeat."""
import json, os, time
from contextlib import contextmanager
from pathlib import Path


def replace(tmp, path, must=True):
    """os.replace with retries: on this server another program (scanner, reader) can hold the file for a moment.
    Seen once during the preparation, where it stopped a running check."""
    for n in range(40):
        try:
            os.replace(tmp, path)
            return True
        except PermissionError:
            time.sleep(.05 * min(n + 1, 10))
    if must:
        os.replace(tmp, path)
    return False


class Ledger:
    def __init__(self, path):
        self.path = Path(path)
        self.d = json.loads(self.path.read_text()) if self.path.exists() else dict(entries=[])
        for e in self.d['entries']:                    # heartbeat gap of a killed process, charged once
            if e.get('open'):
                e.update(open=False, seconds=round(e['seconds'] + 30, 1), note='interrupted, 30 s added')
        self.save()

    def save(self):
        self.d['total_seconds'] = round(self.total(), 1)
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.d, indent=1))
        replace(tmp, self.path, must=False)            # the next heartbeat writes the same total again

    def total(self):
        return sum(e['seconds'] for e in self.d['entries'])

    def add(self, what, seconds, **k):
        self.d['entries'].append(dict(what=what, seconds=round(seconds, 1), **k))
        self.save()

    @contextmanager
    def timed(self, what, **k):
        """yields tick(): call it often, it writes the elapsed seconds"""
        t0, e = time.monotonic(), dict(what=what, seconds=0.0, open=True, at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), **k)
        self.d['entries'].append(e)

        def tick():
            e['seconds'] = round(time.monotonic() - t0, 1)
            self.save()
        tick()
        try:
            yield tick
        finally:
            e['open'] = False
            tick()
