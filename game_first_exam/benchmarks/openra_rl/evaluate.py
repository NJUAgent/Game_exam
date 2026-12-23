"""Deadline and size limits for the simulator's private controller connection."""
from contextlib import contextmanager
import json
import socket
import time

programs = set()
CALLBACK_SECONDS = 30
REPLY_LIMIT = 1 << 20


def read_reply(sock, deadline):
    data = bytearray()
    while len(data) <= REPLY_LIMIT:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Controller took too long")
        sock.settimeout(remaining)
        packet = sock.recv(min(65536, REPLY_LIMIT + 1 - len(data)))
        if not packet:
            return None
        data.extend(packet)
        if b"\n" in packet:
            if len(data) > REPLY_LIMIT or not data.endswith(b"\n"):
                return None
            return json.loads(data)
    return None


@contextmanager
def connect():
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(CALLBACK_SECONDS)
        sock.connect("/channel/worker.sock")
        with sock.makefile("rb", buffering=0) as stream:
            digest = stream.readline(66).strip().decode()
        if digest != "missing" and len(digest) != 64:
            raise RuntimeError("Worker failed to identify the submitted program")
        programs.add(digest)
        if len(programs) != 1:
            raise ValueError("Program changed during grading")

        def call(*values):
            if digest == "missing":
                return None
            data = json.dumps(values, allow_nan=False).encode() + b"\n"
            deadline = time.monotonic() + CALLBACK_SECONDS
            try:
                sock.settimeout(CALLBACK_SECONDS)
                sock.sendall(data)
                return read_reply(sock, deadline)
            except (ValueError, RecursionError, ConnectionError):
                return None

        yield call
