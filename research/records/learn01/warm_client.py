"""Stands in the reader's place in a private folder and hands the request to one longer-lived worker.

It holds no reading and no answer. When the worker does not reply it fails, and the application
reports the reader as unavailable. Standard library only.
"""
import os, sys, time, uuid
from pathlib import Path

box = Path(__file__).resolve().parent / "box"
key = uuid.uuid4().hex
part, ask, reply = box / (key + ".part"), box / (key + ".ask"), box / (key + ".reply")
part.write_bytes(sys.stdin.buffer.read())
os.replace(part, ask)
end = time.time() + 170
while time.time() < end and not (box / "closed").exists():
    if reply.exists():
        sys.stdout.buffer.write(reply.read_bytes())
        reply.unlink()
        sys.exit(0)
    time.sleep(0.02)
sys.exit(1)
