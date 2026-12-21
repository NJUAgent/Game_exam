"""Run a fresh offline controller with per-match writable scratch space."""
import contextlib
import hashlib
import json
import os
from pathlib import Path
import select
import signal
import socket
import subprocess
import sys
import tempfile


def run():
    import ctypes
    import runpy
    if ctypes.CDLL(None).prctl(38, 1, 0, 0, 0) != 0:  # PR_SET_NO_NEW_PRIVS
        raise RuntimeError("Cannot set no_new_privs")
    with contextlib.redirect_stdout(sys.stderr):
        bot = runpy.run_path("/submission/solution.py")
        for line in sys.stdin:
            method, obs = json.loads(line)
            if method != "act":
                raise ValueError("Expected act")
            print(json.dumps(bot["act"](obs), allow_nan=False), file=sys.__stdout__, flush=True)


def supervise(conn, proc):
    # The simulator closes this socket even when act() never returns. Waiting only
    # for process exit would keep the worker busy for every subsequent match.
    poll = select.poll()
    poll.register(conn, select.POLLRDHUP | select.POLLHUP | select.POLLERR)
    try:
        while proc.poll() is None:
            if poll.poll(100):
                break
    finally:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGKILL)
        proc.wait(timeout=5)


def serve():
    path = Path("/channel/worker.sock")
    path.unlink(missing_ok=True)
    with socket.socket(socket.AF_UNIX) as server:
        server.bind(str(path))
        from offline import restrict_network
        restrict_network()
        server.listen(1)
        while True:
            conn, _ = server.accept()
            with conn:
                submission = Path("/submission/solution.py")
                if submission.is_symlink() or not submission.is_file():
                    conn.sendall(b"missing\n")
                    continue
                with submission.open("rb") as f:
                    digest = hashlib.file_digest(f, "sha256").hexdigest()
                with tempfile.TemporaryDirectory(dir="/scratch") as work:
                    os.chown(work, 65534, 65534)
                    try:
                        conn.sendall(digest.encode() + b"\n")
                    except OSError:
                        continue
                    proc = subprocess.Popen(
                        [sys.executable, "-B", __file__, "run"], cwd=work,
                        stdin=conn, stdout=conn, user=65534, group=65534, extra_groups=[],
                        env=dict(os.environ, HOME=work, TMPDIR=work), start_new_session=True,
                    )
                    supervise(conn, proc)


if __name__ == "__main__":
    run() if len(sys.argv) > 1 else serve()
