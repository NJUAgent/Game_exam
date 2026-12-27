"""Run a practice bot against the public CodinGame socket client."""
import http.client
import json
from pathlib import Path
import socket
import subprocess
import sys

BOT_ENV = {"PATH": "/usr/local/bin:/usr/bin:/bin"}


def connect(port):
    """Identify the allowlisted sim before switching to the native practice stream."""
    sock = socket.create_connection(("sim", port), timeout=10)
    try:
        # Unbuffered Python can send an action and its newline separately.
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        sock.sendall((
            f"GET /practice HTTP/1.1\r\nHost: sim:{port}\r\n"
            "Connection: Upgrade\r\nUpgrade: codingame-practice/1\r\n\r\n"
        ).encode("ascii"))
        with http.client.HTTPResponse(sock) as response:
            response.begin()
            if (response.status != 101 or response.getheader("Upgrade") != "codingame-practice/1"
                    or response.getheader("Connection", "").lower() != "upgrade"):
                raise RuntimeError("Practice service rejected the connection")
        # The service waits for this acknowledgement before writing any game bytes.
        sock.sendall(b"start\n")
        sock.settimeout(None)
        return sock
    except Exception:
        sock.close()
        raise


def client(path):
    source = Path(path).resolve(strict=True)
    with connect(8787) as control, control.makefile("rb") as responses:
        control.settimeout(75)
        if responses.readline(256) != b"ready\n":
            raise RuntimeError("Practice service did not start a match")
        with connect(8788) as player, subprocess.Popen(
            [sys.executable, "-I", "-u", str(source)], stdin=player, stdout=player,
            env=BOT_ENV,
        ) as bot:
            player.close()
            try:
                result = json.loads(responses.readline(4096))
            finally:
                if bot.poll() is None:
                    try:
                        bot.wait(timeout=1)
                    except subprocess.TimeoutExpired:
                        bot.kill()
        if "error" in result:
            raise RuntimeError(result["error"])
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    client(sys.argv[1])
