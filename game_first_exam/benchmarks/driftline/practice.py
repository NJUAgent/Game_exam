"""Single-writer practice service. No network endpoint can start a race."""

import json
import os
import signal
import time
import traceback
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from adapter import Adapter, digest
from config_schema import validate_instance
from program import run, validate
from race import official, save
from vision import outline, png


class Session:
    def __init__(self, instance, root):
        self.root, self.instance = root, instance
        self.practice = None
        self.locked = self.collect = False
        self.version = 0
        self.session_id = 0
        self.snapshot = self.receipt = None

    def remaining(self):
        if self.collect or self.locked or (self.root / "end.json").exists():
            return 0
        path = self.root / "start.json"
        if not path.exists():
            return 0
        started = json.loads(path.read_text())["utc"]
        return max(0.0, started + self.instance["development_s"] - time.time())

    def close(self):
        if self.practice:
            self.practice.close()
            self.practice = None

    def reset(self):
        self.close()
        self.practice = Adapter(self.instance)
        self.session_id += 1
        if self.practice.fingerprint() != self.instance["initial_state_sha256"]:
            raise RuntimeError("GO mismatch")

    def handle(self, op, value):
        # Private evidence only. No control data or messages from the candidate are logged.
        if op not in ("spec", "observe", "step", "reset", "run", "submit", "finalize"):
            raise ValueError("operation")
        began = time.time()
        ok = False
        try:
            result = self._handle(op, value)
            ok = True
            return result
        finally:
            g = self.practice
            screen = g.screen if g else None
            record = {
                "op": op,
                "accepted": ok,
                "start": began,
                "end": time.time(),
                "session": self.session_id,
                "tick": g.ticks if g else 0,
                "state": g.status if g else None,
                "metrics": g.metrics() if g else None,
                "frames": screen.captures if screen else 0,
                "renderer": screen.renderer if screen else None,
                "render_s": g.render_seconds if g else 0,
                "version": self.version,
            }
            with (self.root / "practice.jsonl").open("a") as log:
                log.write(json.dumps(record, separators=(",", ":")) + "\n")

    def _handle(self, op, value):
        if self.remaining() <= 0:
            raise ValueError("closed")
        if op == "submit":
            validate(value)
            candidate = {
                "bundle": value,
                "version": self.version + 1,
                "task": digest(self.instance),
            }
            receipt = {"version": self.version + 1, "sha256": digest(candidate)}
            save(self.root / "pending.json", candidate)
            if self.remaining() <= 0:
                raise ValueError("closed")
            (self.root / "pending.json").replace(self.root / "accepted.json")
            self.version += 1
            self.snapshot, self.receipt = (
                json.loads((self.root / "accepted.json").read_text()),
                receipt,
            )
            return receipt
        if op == "finalize" and self.receipt and value == self.receipt:
            self.locked = True
            return dict(sealed=True, **self.receipt)
        if op in ("run", "reset") or self.practice is None:
            self.reset()
        g = self.practice
        if op == "spec":
            return dict(
                **g.spec(),
                outline=png(outline(g.road)),
                remaining_s=self.remaining(),
                receipt=self.receipt,
            )
        if op == "step":
            tick, batch = value
            if type(tick) is not int or tick != g.ticks or not isinstance(batch, list):
                raise ValueError("tick")
            g.advance(batch)
        elif op == "run":
            run(g, value, stop=lambda: self.remaining() <= 0)
        elif op not in ("reset", "observe"):
            raise ValueError("operation")
        return g.observe()

    def finish(self):
        self.close()
        if (
            not (self.root / "start.json").exists()
            or not (self.root / "end.json").exists()
        ):
            raise RuntimeError("missing Harbor clock")
        if self.snapshot and digest(self.snapshot) != self.receipt["sha256"]:
            raise RuntimeError("seal mismatch")
        return official(self.instance, self.root, self.snapshot)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(3)

    def reply(self, status, value):
        raw = json.dumps(value, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        s = self.server.session
        if self.path == "/ready" and s.remaining() > 0:
            return self.reply(200, {"ready": True})
        return self.reply(404, {})

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if self.path != "/practice" or not 0 < size <= 4 * 1024**2:
                raise ValueError()
            op, value = json.loads(self.rfile.read(size))
            result = self.server.session.handle(op, value)
        except (
            KeyError,
            ValueError,
            TypeError,
            OverflowError,
            RecursionError,
            AttributeError,
        ):
            return self.reply(
                400, {"error": "invalid request, stale tick or closed session"}
            )
        except Exception:  # noqa: BLE001 - preserve the last accepted upload on a practice fault
            traceback.print_exc()
            self.server.session.close()
            return self.reply(503, {"error": "practice unavailable"})
        self.reply(200, result)


def main():
    root = Path("/data")
    root.mkdir(exist_ok=True, mode=0o700)
    root.chmod(0o700)
    session = Session(
        validate_instance(json.loads(Path("/srv/instance.json").read_text())), root
    )
    with HTTPServer(("0.0.0.0", 8000), Handler) as server:
        server.session, server.timeout = session, 0.1
        signal.signal(signal.SIGUSR1, lambda *_: setattr(session, "collect", True))
        (root / "server.pid").write_text(str(os.getpid()))
        while not session.collect:
            server.handle_request()
        try:
            session.finish()
        except Exception as exc:  # noqa: BLE001 - let the verifier classify a failed collection
            traceback.print_exc()
            save(root / "final.json", {"fault": type(exc).__name__})
        (root / "collection.ready").touch()
        while True:
            signal.pause()


if __name__ == "__main__":
    main()
