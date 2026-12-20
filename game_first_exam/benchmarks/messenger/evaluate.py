"""Trusted simulator. Only capped JSON action replies cross from the worker."""
from contextlib import contextmanager
import json
import socket

programs = set()


@contextmanager
def connect():
    with socket.socket(socket.AF_UNIX) as sock:
        sock.connect("/channel/worker.sock")
        sock.settimeout(30)
        with sock.makefile("rb") as f:
            digest = f.readline(66).strip().decode()
            if digest != "missing" and len(digest) != 64:
                raise RuntimeError("Worker failed to identify the submitted program")
            programs.add(digest)
            if len(programs) != 1:
                raise ValueError("Program changed during grading")

            def call(*values):
                if digest == "missing":
                    return None
                data = json.dumps(values, allow_nan=False).encode() + b"\n"
                try:
                    sock.sendall(data)
                    line = f.readline(1048577)
                    return json.loads(line) if line.endswith(b"\n") and len(line) <= 1048576 else None
                except (ValueError, RecursionError, ConnectionError):
                    return None
            yield call
