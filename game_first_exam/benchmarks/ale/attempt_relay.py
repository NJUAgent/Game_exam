"""One trusted session, three one-shot workers on the trial's private backend."""
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import select
import signal
import socket
import time

from adapter import Adapter
from grade import grade
from instance_schema import EVALUATION, EXTRA_AGENT_SERVICES
from metric_rules import validate_metrics
from server import Game, Handler as GameHandler, digest
from submit import ATTEMPTS, MAX_SOURCE_BYTES, SECONDS


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


class GameEndpoint(HTTPServer):
    """Only the currently selected worker can reach the GameClient API."""
    def verify_request(self, request, address):
        return address[0] == self.worker


class AuthorEndpoint(HTTPServer):
    def verify_request(self, request, address):
        return address[0] not in self.worker_ips


class Session:
    def __init__(self, root, instance, workers):
        self.root = root
        (root / "attempts").mkdir(parents=True)
        self.instance = instance
        self.workers = workers
        self.deadline = None
        self.closed = False
        self.attempts = []

    def start(self, *_):
        if self.deadline is None and not self.closed:
            self.deadline = time.monotonic() + SECONDS

    def stop(self, *_):
        self.closed = True

    def expired(self):
        return self.closed or self.deadline is None or time.monotonic() >= self.deadline

    def play(self, channel, source, folder):
        # Opening replay is part of the author's wall budget but not the
        # native action budget. Even a cutoff during reset has a zero-step final.
        start = time.monotonic()
        game = Game.open(Adapter, self.instance, None, folder / "sim", max(.001, self.deadline - start))
        game.started = start
        try:
            if game.final is not None:
                raise RuntimeError("ALE initialization failed")
            with GameEndpoint(("0.0.0.0", 8002), GameHandler) as endpoint:
                endpoint.worker = channel.getpeername()[0]
                endpoint.game = game
                if not self.expired():
                    channel.settimeout(max(.001, self.deadline - time.monotonic()))
                    channel.sendall(f"{len(source)}\n".encode() + source)
                while not self.expired():
                    ready, _, _ = select.select([endpoint, channel], [], [], .1)
                    if channel in ready:
                        with channel.makefile("rb") as stream:
                            raw = stream.read(65537)
                        if not raw:
                            # A worker killed by its own resource limit still
                            # earns the points already recorded by the simulator.
                            return {"controller_status": "disconnected"}
                        status = json.loads(raw)
                        return {"controller_status": "exited", "controller_exit": status["controller_exit"],
                                "controller_log_tail": status["controller_log_tail"]}
                    if endpoint in ready and not self.expired():
                        endpoint.handle_request()
        except TimeoutError:
            if not self.expired():
                raise
        finally:
            channel.close()
            game.finalize("time_limit" if self.expired() else "agent_finished")
            game.close()
        return {"controller_status": "deadline"}

    def submit(self, source):
        if self.expired():
            return {"error": "authoring session is closed"}
        if len(self.attempts) >= ATTEMPTS:
            return {"error": "all three attempts have been used"}
        if not 0 < len(source) <= MAX_SOURCE_BYTES:
            return {"error": "controller.py must be 1 byte to 1 MiB"}
        number = len(self.attempts) + 1
        folder = self.root / "attempts" / f"attempt-{number}"
        folder.mkdir()
        frozen = folder / "controller.py"
        frozen.write_bytes(source)
        frozen.chmod(0o444)
        worker = EXTRA_AGENT_SERVICES[number - 1]
        row = {"attempt": number, "worker": worker, "controller_sha256": hashlib.sha256(source).hexdigest()}
        self.attempts.append(row)
        try:
            row.update(self.play(self.workers[worker], source, folder))
            final = json.loads((folder / "sim/final.json").read_bytes())
            result = grade(final, self.instance, validate_metrics)
            if result["infra_error"]:
                raise RuntimeError("ALE environment error")
            dump(folder / "result.json", result)
            row.update(primary_score=result["primary_score"], native_return=result["return"],
                       steps=result["steps"], reason=result["reason"])
        except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
            row["error"] = "attempt infrastructure failed"
            dump(folder / "infrastructure.json", {"type": type(exc).__name__, "detail": str(exc)})
        dump(folder / "attempt.json", row)
        return {**row, "attempts_remaining": ATTEMPTS - number,
                "best_score": max(r.get("primary_score", 0) for r in self.attempts)}

    def seal(self):
        self.closed = True
        valid = [row for row in self.attempts if "primary_score" in row]
        if valid:
            winner = max(valid, key=lambda row: row["primary_score"])["attempt"]
            final = json.loads((self.root / f"attempts/attempt-{winner}/sim/final.json").read_bytes())
        else:
            winner = None
            final = {"reason": "no_submission" if not self.attempts else "environment_error",
                     "instance_sha256": digest(self.instance), "steps": 0, "return": 0.0,
                     "success": False, "metrics": {"normalized_score": 0.0, "target_fraction": 0.0,
                                                  "native_return": 0.0}}
        dump(self.root / "best-of-three.json", {"evaluation": EVALUATION, "attempts": self.attempts,
                                                "best_attempt": winner})
        dump(self.root / "final.json", final)
        (self.root / "collection.ready").touch()


class Handler(BaseHTTPRequestHandler):
    timeout = 3

    def do_GET(self):
        if self.path != "/ready":
            self.send_error(404)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ale-attempts")

    def do_POST(self):
        if self.path != "/submit":
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= MAX_SOURCE_BYTES:
                raise ValueError("controller.py must be 1 byte to 1 MiB")
            source = self.rfile.read(size)
            if len(source) != size:
                raise ValueError("incomplete controller source")
        except ValueError as exc:
            self.send_error(400, str(exc))
            return
        response = json.dumps(self.server.session.submit(source)).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)


def main():
    if int(os.environ["RCB_WALL_CLOCK_S"]) != SECONDS:
        raise ValueError("wrong session budget")
    workers = {}
    session = Session(Path("/data"), json.loads(Path("/srv/instance.json").read_bytes()), workers)
    signal.signal(signal.SIGUSR2, session.start)
    signal.signal(signal.SIGUSR1, session.stop)
    # Register outgoing worker control channels before allowing any source
    # submission. No worker listens on the bridge or mounts simulator files.
    with socket.create_server(("0.0.0.0", 8001)) as listener:
        listener.settimeout(30)
        while len(workers) < ATTEMPTS:
            channel, (ip, _) = listener.accept()
            for service in EXTRA_AGENT_SERVICES:
                try:
                    if service not in workers and socket.gethostbyname(service) == ip:
                        workers[service] = channel
                        break
                except socket.gaierror:
                    continue
            else:
                channel.close()
    with AuthorEndpoint(("0.0.0.0", 8000), Handler) as server:
        server.worker_ips = {channel.getpeername()[0] for channel in workers.values()}
        server.session = session
        server.timeout = .1
        session.root.joinpath("server.pid").write_text(str(os.getpid()))
        while not session.closed:
            server.handle_request()
    session.seal()
    # Remain available to Harbor's idempotent collection hook.
    while True:
        signal.pause()


if __name__ == "__main__":
    main()
