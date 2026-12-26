"""Harbor bounds access to the practice service and stops main before collection."""
import gzip
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile

from adapter import ROOT, LIMIT, check_source, digest, duel
from instance_schema import PROGRAM

DATA = Path("/data")


class Practice:
    def __init__(self, instance, data):
        self.data = data
        self.config = json.loads(instance.read_bytes())
        self.sha = digest(instance.read_bytes())
        self.used = 0
        self.sealed = False
        (data / "practice.jsonl").touch()

    def status(self):
        return dict(protocol=PROGRAM, seed_range=[0, 2147483647],
                    opponents=["builtin", "self", "custom"], practice_used=self.used)

    def play(self, body):
        if self.sealed:
            raise ValueError("practice closed")
        seat, seed, opponent = body["seat"], body["seed"], body["opponent"]
        if (type(seat) is not int or seat not in (1, 2) or type(seed) is not int
                or not 0 <= seed <= 2147483647 or opponent not in self.status()["opponents"]
                or set(body) != {"seat", "seed", "source", "opponent"} | ({"other"} if opponent == "custom" else set())):
            raise ValueError("invalid practice request")
        source = check_source(body["source"].encode())
        if opponent == "custom":
            other = check_source(body["other"].encode())
        elif opponent == "self":
            other = source
        else:
            other = (ROOT / "practice_bot.js").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            replay = Path(tmp) / "match.log.gz"
            game = duel([source, other] if seat == 1 else [other, source], seed, replay, 30)
            if self.sealed:
                raise ValueError("practice closed")
            self.used += 1
            del game["replay"]
            with (self.data / "practice.jsonl").open("a") as log:
                print(json.dumps(dict(game=game, seat=seat, opponent=opponent)), file=log)
            transcript = [s for s in gzip.decompress(replay.read_bytes()).decode().splitlines()
                          if s.startswith(f"PLR{seat}|")]
            return dict(game=game, seat=seat, opponent=opponent, transcript=transcript, **self.status())

    def seal(self):
        self.sealed = True
        evidence = dict(protocol=PROGRAM, instance_sha256=self.sha, practice_used=self.used)
        (self.data / "final.json").write_text(json.dumps(evidence))
        (self.data / "collection.ready").touch()


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(3)

    def send(self, status, value):
        data = json.dumps(value, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/status":
            self.send(200, self.server.practice.status())
        else:
            self.send(404, {})

    def do_POST(self):
        if self.path != "/practice":
            return self.send(404, {})
        try:
            n = int(self.headers.get("Content-Length", "-1"))
            if not 0 < n <= LIMIT * 12 + 2048:
                raise ValueError("invalid request length")
            reply = self.server.practice.play(json.loads(self.rfile.read(n)))
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            return self.send(400, {"error": str(exc)})
        except subprocess.TimeoutExpired:
            return self.send(408, {"error": "practice deadline reached"})
        except (OSError, RuntimeError, subprocess.SubprocessError):
            (DATA / "service-error").touch()
            return self.send(503, {"error": "native worker unavailable"})
        self.send(200, reply)


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    (DATA / "practice.jsonl").touch()
    server = HTTPServer(("0.0.0.0", 8000), Handler)
    server.practice = Practice(ROOT / "instance.json", DATA)
    def collect(_sig, _frame):
        # Do not interrupt a log append or count a partially finished game.
        server.practice.sealed = True
    signal.signal(signal.SIGUSR1, collect)
    (DATA / "server.pid").write_text(str(os.getpid()))
    server.timeout = 0.2
    while not server.practice.sealed:
        server.handle_request()
    if not (DATA / "service-error").exists():
        server.practice.seal()
    # Keep the service alive while Harbor copies both sealed files.
    signal.pause()
