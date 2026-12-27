"""Relay only the official seat's stdin and stdout across a local socket."""
import hashlib
import os
import select
import socket
import subprocess
import sys
import time

WIRE = "seat.sock"


def proxy():
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as peer:
        deadline = time.monotonic() + 0.8
        while True:
            try:
                peer.connect(os.path.join(sys.argv[2], WIRE))
                break
            except (FileNotFoundError, ConnectionRefusedError):
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.005)
        inputs = [0, peer]
        while True:
            ready, _, _ = select.select(inputs, [], [])
            try:
                if peer in ready:
                    data = peer.recv(65536)
                    if not data:
                        return
                    sys.stdout.buffer.write(data)
                    sys.stdout.buffer.flush()
                if 0 in ready:
                    data = os.read(0, 65536)
                    if data:
                        peer.sendall(data)
                    else:
                        inputs.remove(0)
                        peer.shutdown(socket.SHUT_WR)
            except (BrokenPipeError, ConnectionResetError):
                return


def worker():
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
        listener.bind("/wire/" + WIRE)
        os.chmod("/wire/" + WIRE, 0o600)
        listener.listen(1)
        peer, _ = listener.accept()
        # Harbor can start the worker before the judge stages the frozen file.
        with open("/wire/bot.py", "rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        with peer, subprocess.Popen(
            [sys.executable, "-I", "-u", "/wire/bot.py"],
            stdin=peer,
            stdout=peer,
            stderr=subprocess.DEVNULL,
            cwd="/tmp",
            env={"PATH": "/usr/local/bin:/usr/bin:/bin"},
            user=65534,
            group=65534,
            extra_groups=[],
        ) as child:
            # Obtain EOF even when the Python entry point exits immediately.
            # Only the child owns the accepted endpoint while it runs.
            peer.close()
            with open("/wire/launched", "x") as marker:
                marker.write(digest)
            # The judge runner bounds the entire match and removes the seat container.
            child.wait()


if __name__ == "__main__":
    {"proxy": proxy, "worker": worker}[sys.argv[1]]()
