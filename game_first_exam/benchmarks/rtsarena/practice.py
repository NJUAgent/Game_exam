"""Single-flight practice. Only accepted submissions can become official entries."""

import json
import os
import re
import signal
import subprocess
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from adapter import PROTOCOL, STYLES, TUNE, digest, instance_digest, play, valid

DATA = Path("/data")
INSTANCE = Path("/srv/instance.json")


class Practice:
    def __init__(self, data, instance):
        self.data, self.instance = data, instance
        self.used = 0
        self.sealed = False
        self.entry = None
        self.cache = {}

    def remaining(self, now=None):
        start = self.data / "start.json"
        if self.sealed or (self.data / "end.json").exists() or not start.exists():
            return 0
        deadline = json.loads(start.read_text())["utc"] + 1800
        return max(0, deadline - (time.time() if now is None else now))

    def status(self):
        return dict(
            protocol=PROTOCOL,
            seeds=TUNE,
            opponents=["idle", *STYLES],
            remaining_s=self.remaining(),
            ticks_left=450000 - self.used,
            submitted=self.entry and self.entry["sha256"],
        )

    def run(self, op, body):
        key = body["request_id"]
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", key):
            raise ValueError("bad id")
        token = digest(json.dumps([op, body], sort_keys=True).encode())
        if key in self.cache:
            old, path = self.cache[key]
            if old != token:
                raise ValueError("conflicting request")
            return json.loads(path.read_text())
        if len(self.cache) >= 500 or not self.remaining():
            raise ValueError("closed")
        source = body["source"]
        if not valid(source):
            raise ValueError("invalid module")
        sha = digest(source.encode())
        if op == "submit":
            accepted = time.time()
            if not self.remaining(accepted):
                raise ValueError("closed")
            self.entry = dict(source=source, sha256=sha, accepted=accepted)
            reply = {"sha256": sha}
        elif op == "practice":
            seed, seat, bot, limit, paired = (
                body[k] for k in ("seed", "seat", "bot", "limit", "paired")
            )
            if (
                type(seed) != int
                or seed not in TUNE
                or type(seat) != int
                or seat not in (1, 2)
                or bot not in ("idle", *STYLES)
                or type(limit) != int
                or not 1 <= limit <= min(15000, 450000 - self.used)
                or type(paired) != bool
            ):
                raise ValueError("bad practice settings")
            reply = play(
                [source], seed=seed, seat=seat, bot=bot, limit=limit, paired=paired
            )
            if self.sealed:
                raise ValueError("closed")
            self.used += max(1, reply["ticks"])
        else:
            raise ValueError("unknown operation")
        reply.update(self.status())
        path = self.data / ("reply-" + key)
        path.write_text(json.dumps(reply))
        self.cache[key] = (token, path)
        with (self.data / "practice.jsonl").open("a") as f:
            print(json.dumps(dict(op=op, key=key, sha256=sha, used=self.used)), file=f)
        return reply

    def seal(self):
        self.sealed = True
        end = json.loads((self.data / "end.json").read_text())
        record = dict(
            protocol=PROTOCOL,
            sealed=True,
            trial=end["trial"],
            clock=end,
            practice_ticks=self.used,
            instance_sha256=instance_digest(self.instance),
            **(self.entry or {"source": "", "sha256": None}),
        )
        tmp = self.data / "final.tmp"
        tmp.write_text(json.dumps(record))
        tmp.replace(self.data / "entry.json")
        (self.data / "collection.ready").touch()


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(3)

    def send(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.send(
            200, self.server.practice.status()
        ) if self.path == "/status" else self.send(404, {})

    def do_POST(self):
        try:
            n = int(self.headers["Content-Length"])
            if not 0 < n <= 1600000 or self.path not in ("/submit", "/practice"):
                raise ValueError()
            value = self.server.practice.run(
                self.path[1:], json.loads(self.rfile.read(n))
            )
        except (KeyError, TypeError, ValueError, RecursionError) as exc:
            return self.send(400, {"error": str(exc)[:120]})
        except (OSError, subprocess.SubprocessError):
            return self.send(503, {"error": "worker unavailable"})
        self.send(200, value)


if __name__ == "__main__":
    (DATA / "practice.jsonl").touch()
    server = HTTPServer(("0.0.0.0", 8000), Handler)
    server.practice = Practice(DATA, INSTANCE)
    signal.signal(signal.SIGUSR1, lambda *_: server.practice.seal())
    (DATA / "server.pid").write_text(str(os.getpid()))
    server.serve_forever()
