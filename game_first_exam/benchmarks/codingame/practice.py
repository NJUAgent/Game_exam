"""Expose one practice seat and a public score over the isolated trial network."""
from contextlib import contextmanager
import hashlib
import http.client
import time
import json
from pathlib import Path
import socket
import subprocess
import tempfile
import threading

DATA = Path("/data")
SESSIONS = Path("/practice-evidence/sessions.jsonl")


@contextmanager
def listener(path):
    if isinstance(path, int):
        with socket.create_server(("", path), backlog=1) as server:
            yield server
        return
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.bind(str(path))
        sock.listen(1)
        try:
            yield sock
        finally:
            path.unlink(missing_ok=True)


def accept_practice(sock, port):
    """Only switch the fixed sim endpoint to the practice protocol."""
    sock.settimeout(10)
    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    with sock.makefile("rb") as request:
        if request.readline(128) != b"GET /practice HTTP/1.1\r\n":
            raise ValueError("Expected a practice request")
        headers = http.client.parse_headers(request)
        if (headers.get_all("Host") != [f"sim:{port}"] or headers.get("Upgrade") != "codingame-practice/1"
                or headers.get("Connection", "").lower() != "upgrade"):
            raise ValueError("Unexpected practice endpoint or protocol")
        sock.sendall(b"HTTP/1.1 101 Switching Protocols\r\n"
                     b"Connection: Upgrade\r\nUpgrade: codingame-practice/1\r\n\r\n")
        if request.readline(16) != b"start\n":
            raise ValueError("Missing practice acknowledgement")
    sock.settimeout(None)


def relay(source, destination):
    try:
        while data := source.recv(65536):
            destination.sendall(data)
    except OSError:
        pass
    finally:
        try:
            destination.shutdown(socket.SHUT_WR)
        except OSError:
            pass


def attach(referee, player):
    try:
        peer, _ = referee.accept()
    except OSError:
        return
    with peer:
        writer = threading.Thread(target=relay, args=(player, peer), daemon=True)
        writer.start()
        relay(peer, player)


def play(control, config):
    from match import ROOT, native

    exam = config["id"]
    with tempfile.TemporaryDirectory(prefix="codingame-practice-") as tmp:
        directory = Path(tmp)
        with listener(directory / "seat.sock") as referee, listener(8788) as waiting:
            referee.settimeout(5)
            waiting.settimeout(5)
            control.sendall(b"ready\n")
            player, _ = waiting.accept()
            with player:
                accept_practice(player, 8788)
                bridge = threading.Thread(target=attach, args=(referee, player), daemon=True)
                bridge.start()
                command = f"python3 -I -u {ROOT}/seat.py proxy {directory}"
                result = native(config, exam, "practice", 0, ("submission", *config["styles"]), directory, command)
                log = SESSIONS.parent
                log.mkdir(exist_ok=True)
                data = DATA
                data.mkdir(exist_ok=True)
                index = len(list(data.glob("practice-[0-9]*.json")))
                raw = (directory / "game.json").read_bytes()
                (data / f"practice-{index:03d}.json").write_bytes(raw)
                record = dict(exam=exam, finished_ns=time.time_ns(), native_sha256=hashlib.sha256(raw).hexdigest(),
                              views=result["views"], scores=result["scores"])
                with SESSIONS.open("a") as records:
                    records.write(json.dumps(record) + "\n")
                return {key: result[key] for key in ("scores", "points", "submission_seat")}


def serve():
    from match import ROOT, load

    config = load(ROOT / "exam.json")
    with listener(8787) as server:
        DATA.mkdir(exist_ok=True)
        Path("/tmp/practice-ready").touch()
        while True:
            control, _ = server.accept()
            with control:
                try:
                    accept_practice(control, 8787)
                    result = play(control, config)
                    control.sendall(json.dumps(result).encode() + b"\n")
                except (OSError, KeyError, ValueError, http.client.HTTPException, subprocess.SubprocessError):
                    try:
                        control.sendall(b'{"error":"Practice match failed"}\n')
                    except OSError:
                        pass


def seal():
    from match import ROOT, load, save

    cfg = load(ROOT / "exam.json")
    receipts = [json.loads(line) for line in SESSIONS.read_text().splitlines()] if SESSIONS.exists() else []
    save(DATA / "practice-receipts.json", receipts)
    save(DATA / "summary.json", dict(exam=cfg["id"], revision=cfg["revision"], condition="practice",
                                    sealed_ns=time.time_ns(), matches=[]))


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["seal"]:
        seal()
    else:
        serve()
