"""One offline subprocess per match, no native simulator or result mount."""
import contextlib
import json
import hashlib
from pathlib import Path
import os
import signal
import socket
import subprocess
import sys


def run():
    import ctypes
    import runpy
    # Keep the unprivileged callback process and its children from gaining privileges via exec.
    if ctypes.CDLL(None).prctl(38, 1, 0, 0, 0) != 0:  # PR_SET_NO_NEW_PRIVS
        raise RuntimeError("Cannot set no_new_privs")
    with contextlib.redirect_stdout(sys.stderr):
        bot = runpy.run_path("/submission/solution.py")
        cpu = float(os.getenv("CALLBACK_CPU", "0"))
        # One process per episode. Restore the same list in place on every
        # tick, even if the previous callback mutated its local copy.
        manual = []
        for line in sys.stdin:
            method, obs, sentences = json.loads(line)
            manual[:] = sentences
            signal.setitimer(signal.ITIMER_PROF, cpu)
            if method != "act":
                raise ValueError("Expected act")
            result = bot["act"](obs, manual)
            signal.setitimer(signal.ITIMER_PROF, 0)
            print(json.dumps(result, allow_nan=False), file=sys.__stdout__, flush=True)


def serve():
    path = "/channel/worker.sock"
    if os.path.exists(path):
        os.unlink(path)
    with socket.socket(socket.AF_UNIX) as server:
        server.bind(path)
        from offline import restrict_network
        restrict_network()
        server.listen(1)
        while True:
            conn, _ = server.accept()
            with conn:
                path = Path("/submission/solution.py")
                if path.is_symlink() or not path.is_file():
                    conn.sendall(b"missing\n")
                    continue
                with path.open("rb") as f:
                    digest = hashlib.sha256()
                    for block in iter(lambda: f.read(65536), b""):
                        digest.update(block)
                conn.sendall(digest.hexdigest().encode() + b"\n")
                proc = subprocess.Popen([sys.executable, "-B", __file__, "run"], stdin=conn,
                                        stdout=conn, user=65534, group=65534, extra_groups=[],
                                        start_new_session=True)
                try:
                    proc.wait()
                finally:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass


if __name__ == "__main__":
    run() if len(sys.argv) > 1 else serve()
