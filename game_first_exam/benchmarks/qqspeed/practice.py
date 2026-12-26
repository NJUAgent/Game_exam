"""Single-writer practice service. No network endpoint can start a race."""

import json
import os
import select
import signal
import socket
import time
import traceback
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from adapter import Adapter, digest
from config_schema import validate_instance
from program import run, validate
from race import official, save
import base64


class Session:
    def __init__(self, instance, root):
        self.root, self.instance = root, instance
        self.practice = None
        self.locked = self.collect = False
        self.version = self.episode = 0
        self.snapshot = self.receipt = None
        self.renderer = None
        self.fast = False

    def remaining(self):
        if self.collect or self.locked or (self.root / "end.json").exists():
            return 0
        path = self.root / "start.json"
        if not path.exists():
            return 0
        start = json.loads(path.read_text())["utc"]
        return max(0.0, start + self.instance["development_s"] - time.time())

    def close(self):
        if self.practice:
            self.practice.close()
            self.practice = None

    def reset(self, fast=False):
        self.episode += 1
        self.fast = fast
        if self.practice is None:
            self.practice = Adapter(self.instance)
        else:
            self.practice.restart(fast=fast)
        if self.renderer not in (None, self.practice.renderer):
            raise RuntimeError("practice renderer changed")
        self.renderer = self.practice.renderer
        if self.practice.fingerprint() != self.instance["initial_state_sha256"]:
            raise RuntimeError("GO mismatch")

    def handle(self, op, value, *, cancelled=lambda: False):
        start = time.monotonic()
        result = self._request(op, value, cancelled)
        if self.remaining() <= 0 and op not in ("finalize", "submit"):
            raise ValueError("closed")
        if op in ("reset", "step", "run", "observe", "spec"):
            event = dict(op=op, seconds=time.monotonic()-start, episode=self.episode,
                         fast=self.fast, **self.practice.timing())
            with (self.root / "practice.jsonl").open("a") as log:
                log.write(json.dumps(event) + "\n")
        return result

    def _request(self, op, value, cancelled):
        if self.remaining() <= 0:
            raise ValueError("closed")
        if op == "submit":
            validate(value)
            candidate = dict(
                bundle=value, version=self.version + 1, task=digest(self.instance)
            )
            receipt = dict(version=self.version + 1, sha256=digest(candidate))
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
        fast = op == "run" and validate(value) == "actions"
        if self.fast and op in ("observe", "step"):
            raise ValueError("use reset after tape evaluation")
        if op == "spec" and self.practice and hasattr(self, "public_spec"):
            return dict(
                **self.public_spec,
                episode=self.episode,
                remaining_s=self.remaining(),
                receipt=self.receipt,
            )
        if op in ("run", "reset") or self.practice is None:
            self.reset(fast=fast)
        g = self.practice
        if op == "spec":
            self.public_spec = dict(**g.spec(), outline=g.outline)
            return dict(
                **g.spec(),
                outline=g.outline,
                episode=self.episode,
                remaining_s=self.remaining(),
                receipt=self.receipt,
            )
        if op == "step":
            episode, tick, batch = value
            if (
                episode != self.episode
                or type(tick) is not int
                or tick != g.ticks
                or not isinstance(batch, list)
            ):
                raise ValueError("tick")
            g.advance(batch)
        elif op == "run":
            def stop():
                return self.remaining() <= 0 or cancelled()

            if fast:
                g.fast_tape(value["actions.json"], stop)
            else:
                run(g, value, stop=stop)
        elif op not in ("reset", "observe"):
            raise ValueError("operation")
        if self.remaining() <= 0:
            raise ValueError("closed")
        return dict(
            **g.observe(),
            episode=self.episode,
            png=base64.b64encode(g.screenshot()).decode() if op == "observe" else None,
        )

    def finish(self):
        self.close()
        if (
            not (self.root / "start.json").exists()
            or not (self.root / "end.json").exists()
        ):
            raise RuntimeError("missing Harbor clock")
        if self.snapshot and digest(self.snapshot) != self.receipt["sha256"]:
            raise RuntimeError("seal mismatch")
        return official(self.instance, self.root, self.snapshot, self.renderer)


def disconnected(conn):
    # Only check after reading a complete request. Never consume another byte.
    try:
        return bool(select.select([conn], [], [], 0)[0]) and not conn.recv(
            1, socket.MSG_PEEK | socket.MSG_DONTWAIT
        )
    except BlockingIOError:
        return False
    except OSError:
        return True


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
            if self.path != "/practice" or not 0 < size <= 1 * 1024**2:
                raise ValueError()

            def unique(pairs):
                if len(dict(pairs)) != len(pairs):
                    raise ValueError("duplicate key")
                return dict(pairs)

            op, value = json.loads(
                self.rfile.read(size),
                object_pairs_hook=unique,
                parse_constant=lambda _: None,
            )
            if not isinstance(op, str):
                raise ValueError("operation")
            json.dumps(value, allow_nan=False)
            def cancelled():
                return disconnected(self.connection)

            result = self.server.session.handle(op, value, cancelled=cancelled)
            if op == "run" and cancelled():
                return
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
        except Exception:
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
        except Exception as exc:
            traceback.print_exc()
            save(
                root / "final.json",
                {"fault": type(exc).__name__, "detail": str(exc)[:1000]},
            )
        (root / "collection.ready").touch()
        while True:
            signal.pause()


if __name__ == "__main__":
    main()
