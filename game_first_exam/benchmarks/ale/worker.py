"""One controller per private PID namespace. No host paths, Docker API or credentials."""
import ctypes
import fcntl
import json
import os
import select
import signal
import socket
import subprocess
import sys
import time

from submit import MAX_SOURCE_BYTES


def execute(channel, source):
    fd = os.memfd_create("controller.py", os.MFD_ALLOW_SEALING)
    try:
        os.write(fd, source)
        os.fchmod(fd, 0o444)
        fcntl.fcntl(fd, fcntl.F_ADD_SEALS, fcntl.F_SEAL_WRITE | fcntl.F_SEAL_SHRINK
                    | fcntl.F_SEAL_GROW | fcntl.F_SEAL_SEAL)
        proc = subprocess.Popen(
            [sys.executable, "-u", "-P", f"/proc/self/fd/{fd}"], pass_fds=(fd,),
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            cwd="/tmp", env={"GAME_URL": "http://sim:8002", "PYTHONPATH": "/app",
                             "PYTHONDONTWRITEBYTECODE": "1", "OPENBLAS_NUM_THREADS": "1"},
        )
    finally:
        os.close(fd)
    tail = b""
    inputs = [channel, proc.stdout]
    try:
        while proc.poll() is None:
            ready, _, _ = select.select(inputs, [], [], 0.1)
            if channel in ready:  # Simulator closed the session at the deadline.
                return
            if proc.stdout in ready:
                chunk = os.read(proc.stdout.fileno(), 65536)
                if chunk:
                    tail = (tail + chunk)[-4096:]
                else:
                    inputs.remove(proc.stdout)
    finally:
        # PID 1 is the only persistent process; reap even detached descendants
        # before another worker is allowed to play on this trial's backend.
        if os.getpid() == 1:
            try:
                os.kill(-1, signal.SIGKILL)
            except ProcessLookupError:
                pass
        proc.wait()
        tail = (tail + proc.stdout.read())[-4096:]
        proc.stdout.close()
    channel.sendall(json.dumps({"controller_exit": proc.returncode,
                                "controller_log_tail": tail.decode(errors="replace")}).encode())


def main():
    if os.getpid() != 1 or os.getuid() != 65534:
        raise SystemExit("expected an unprivileged private worker container")
    # PR_SET_NO_NEW_PRIVS is inherited by the controller and its descendants.
    if ctypes.CDLL(None).prctl(38, 1, 0, 0, 0) != 0:
        raise SystemExit("could not disable privilege elevation")
    for _ in range(150):
        try:
            channel = socket.create_connection(("sim", 8001), timeout=2)
            break
        except OSError:
            time.sleep(0.2)
    else:
        raise SystemExit("simulator unavailable")
    with channel:
        channel.settimeout(None)
        with channel.makefile("rb", buffering=0) as stream:
            header = stream.readline(16)
            if header:
                size = int(header)
                if not 0 < size <= MAX_SOURCE_BYTES:
                    raise ValueError("invalid controller length")
                source = channel.recv(size, socket.MSG_WAITALL)
                if len(source) == size:
                    execute(channel, source)
    # Keep the service available for Harbor's standard collection hook.
    signal.pause()


if __name__ == "__main__":
    main()
