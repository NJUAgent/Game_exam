"""Expose one practice seat and a public score over the isolated trial network."""
from contextlib import contextmanager
import hashlib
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
                # Forward the last part of a turn immediately, even for small writes.
                player.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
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
            with control, control.makefile("rb") as request:
                control.settimeout(10)
                try:
                    if request.readline(16) != b"start\n":
                        continue
                    result = play(control, config)
                    control.sendall(json.dumps(result).encode() + b"\n")
                except (OSError, KeyError, ValueError, subprocess.SubprocessError):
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
