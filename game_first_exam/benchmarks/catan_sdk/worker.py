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
        from catan.models.state import GameState, TradeProposal
        cpu = float(os.environ["CALLBACK_CPU"])
        if cpu != 0.5:
            raise RuntimeError("Unexpected Catan CPU budget")
        bot = runpy.run_path("/submission/solution.py")
        for line in sys.stdin:
            method, *args = json.loads(line)
            signal.setitimer(signal.ITIMER_PROF, cpu)
            if method == "init":
                player = bot["Player"](*args)
                result = True
            else:
                state = GameState.model_validate(args[0])
                extra = [TradeProposal.model_validate(x) if isinstance(x, dict) else x for x in args[1:]]
                result = getattr(player, method)(state, *extra).model_dump(mode="json")
            signal.setitimer(signal.ITIMER_PROF, 0)
            print(json.dumps(result, allow_nan=False), file=sys.__stdout__, flush=True)


def supervise(conn, proc):
    # The simulator closes this socket even when a callback never returns. Waiting only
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
    pending = path.with_suffix(".starting")
    path.unlink(missing_ok=True)
    pending.unlink(missing_ok=True)
    with socket.socket(socket.AF_UNIX) as server:
        server.bind(str(pending))
        from offline import restrict_network
        restrict_network()
        server.listen(1)
        # Both Compose and the SDK tests treat the socket path as the readiness signal.
        pending.replace(path)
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
