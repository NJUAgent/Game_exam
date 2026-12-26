"""Single-flight practice service; the host clock and collection channel are private."""
import gzip
import json
import os
import re
import signal
import subprocess
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from adapter import PROTOCOL, SOURCE_LIMIT, digest, drive

DATA = Path("/data")
CACHE = Path("/tmp/practice-cache")
INSTANCE = Path("/srv/instance.json")


class Practice:
    def __init__(self, instance, data, cache):
        self.instance = instance
        self.data = data
        self.cache = cache
        cache.mkdir(exist_ok=True)
        self.used = 0
        self.clean = set()
        self.last_source = ""
        self.sealed = False

    def remaining(self):
        if self.sealed or (self.data / "end.json").exists():
            return 0
        start = self.data / "start.json"
        if not start.exists():
            return 0
        return max(0, json.loads(start.read_text())["utc"] + self.instance["development_s"] - time.time())

    def status(self):
        return {"protocol": PROTOCOL, "tracks": self.instance["practice_tracks"],
                "time_left_s": self.remaining(), "practice_used": self.used}

    def run(self, op, body):
        track, source, key = body["track"], body["source"], body["request_id"]
        if track not in self.instance["practice_tracks"] or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", key):
            raise ValueError("invalid practice track or request_id")
        raw = source.encode("utf-8")
        if len(raw) > SOURCE_LIMIT:
            raise ValueError("driver exceeds source size limit")
        sha = digest(raw)
        token = digest(json.dumps([op, track, sha]).encode())
        path = self.cache / key
        if path.exists():
            with gzip.open(path, "rt") as f:
                previous = json.load(f)
            if previous["token"] != token:
                raise ValueError("request_id already bound to another request")
            return previous["reply"]
        left = self.remaining()
        if left <= 0:
            raise ValueError("practice window closed")
        result = drive(raw, op, track, self.instance["practice_seed"], timeout=left)
        if self.remaining() <= 0:
            raise ValueError("practice window closed")
        row = result["classification"][0]
        if op == "practice":
            self.used += 1
            if row["status"] == "FINISHED" and not row["offTracks"] and not row["strikes"]:
                self.clean.add(sha)
                self.last_source = source
        audit = {"operation": op, "request_id": key, "utc": time.time(), "track": track,
                 "source_sha256": sha, "status": row["status"], "lapTime": row["lapTime"]}
        with (self.data / "practice.jsonl").open("a") as f:
            print(json.dumps(audit), file=f)
        reply = {**result, **self.status()}
        with gzip.open(path.with_suffix(".tmp"), "wt", compresslevel=1) as f:
            json.dump({"token": token, "reply": reply}, f)
        path.with_suffix(".tmp").replace(path)
        return reply

    def seal(self):
        self.sealed = True
        end = json.loads((self.data / "end.json").read_text())
        evidence = {"protocol": PROTOCOL, "instance_sha256": digest(INSTANCE.read_bytes()),
                    "practice_used": self.used, "clean": sorted(self.clean),
                    "last_source": self.last_source, "clock": end}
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
        if self.path not in ("/practice", "/validate"):
            return self.send(404, {})
        try:
            n = int(self.headers.get("Content-Length", "-1"))
            if not 0 < n <= SOURCE_LIMIT * 6 + 2048:
                raise ValueError("invalid request length")
            reply = self.server.practice.run(self.path[1:], json.loads(self.rfile.read(n)))
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            return self.send(400, {"error": str(exc)})
        except subprocess.TimeoutExpired:
            return self.send(408, {"error": "practice deadline reached"})
        except (OSError, subprocess.SubprocessError):
            (DATA / "service-error").touch()
            return self.send(503, {"error": "native worker unavailable"})
        self.send(200, reply)


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    (DATA / "practice.jsonl").touch()
    server = HTTPServer(("0.0.0.0", 8000), Handler)
    server.practice = Practice(json.loads(INSTANCE.read_text()), DATA, CACHE)
    def collect(_sig, _frame):
        if not (DATA / "service-error").exists():
            server.practice.seal()
    signal.signal(signal.SIGUSR1, collect)
    (DATA / "server.pid").write_text(str(os.getpid()))
    server.serve_forever()
