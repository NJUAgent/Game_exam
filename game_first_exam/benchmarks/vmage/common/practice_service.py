"""Practice-only supervisor. Each episode owns a fresh isolated native process."""
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import traceback
import urllib.error
import urllib.request
from http.server import HTTPServer
from pathlib import Path

import server as standard


class PracticeRecorder(standard.Recorder):
    """Keep episode events and final evidence without encoding transient replay video."""

    def frame(self, frame):
        pass


class Practice:
    def __init__(self, levels, seconds, output):
        self.levels = levels
        self.seconds = seconds
        self.deadline = None
        self.output = Path(output)
        self.output.mkdir(parents=True, exist_ok=True)
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        self.episode = 0
        self.process = None
        self.scratch = None
        self.history = []
        self.sealed = False
        self.failed = False

    @property
    def remaining(self):
        return self.seconds if self.deadline is None else max(0, self.deadline - time.monotonic())

    def status(self):
        return {
            "protocol": "game-standard/2.2",
            "practice": True,
            "levels": sorted(self.levels),
            "episode": self.episode if self.process is not None else None,
            "time_left_s": self.remaining,
        }

    def request(self, path, body=None, timeout=15):
        request = urllib.request.Request(
            "http://127.0.0.1:8100" + path,
            data=None if body is None else json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with self.opener.open(request, timeout=timeout) as reply:
                return reply.status, json.load(reply)
        except urllib.error.HTTPError as error:
            with error:
                return error.code, json.load(error)

    def finish_episode(self):
        if self.process is None:
            return None
        process, scratch = self.process, self.scratch
        self.process = self.scratch = None
        try:
            if process.poll() is None:
                process.terminate()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise RuntimeError("practice worker did not exit")
            final = json.loads((Path(scratch.name) / "final.json").read_text())
            if process.returncode or not final["result_valid"]:
                raise RuntimeError("invalid practice simulator result")
            record = {
                "episode": self.episode, "level": self.level,
                "raw_score": final["metrics"]["native_score"],
                "steps": final["steps"], "reason": final["reason"],
            }
            self.history.append(record)
            return record
        except (OSError, ValueError, KeyError, RuntimeError):
            self.failed = True
            raise RuntimeError("practice worker evidence unavailable") from None
        finally:
            scratch.cleanup()

    def start(self, level):
        if level not in self.levels:
            raise ValueError("level is not in the practice pool")
        if self.sealed or self.failed or not self.remaining:
            raise ValueError("practice is closed")
        if self.deadline is None:
            self.deadline = time.monotonic() + self.seconds
        previous = self.finish_episode()
        if not self.remaining:
            raise ValueError("practice time exhausted")
        self.episode += 1
        self.level = level
        self.scratch = tempfile.TemporaryDirectory(prefix="vmage-practice-")
        self.process = subprocess.Popen(
            [sys.executable, __file__, "--episode-worker", "--instance", self.levels[level],
             "--output", self.scratch.name, "--host", "127.0.0.1", "--port", "8100"],
            stdin=subprocess.DEVNULL,
        )
        wait_until = time.monotonic() + min(self.remaining, 45)
        while self.process.poll() is None and time.monotonic() < wait_until:
            try:
                status, spec = self.request("/spec", timeout=.5)
            except (OSError, TimeoutError):
                time.sleep(.1)
                continue
            if status == 200 and spec.get("action_schema"):
                return {"episode": self.episode, "level": level, "spec": spec, "previous": previous,
                        "time_left_s": self.remaining}
            break
        if not self.remaining:
            if self.process.poll() is None:
                self.process.kill()
            self.process.wait()
            self.process = None
            self.scratch.cleanup()
            self.scratch = None
            raise ValueError("practice time exhausted during startup")
        self.failed = True
        raise RuntimeError("practice worker did not become ready")

    def close(self):
        if self.sealed:
            return
        try:
            self.finish_episode()
        except RuntimeError:
            pass
        self.sealed = True
        tmp = self.output / "practice.json.tmp"
        tmp.write_text(json.dumps({"result_valid": not self.failed, "episodes": self.history},
                                  indent=2, allow_nan=False) + "\n")
        tmp.replace(self.output / "practice.json")

    def dispatch(self, path, body=None):
        if path == "/spec" and body is None:
            return 200, self.status()
        if path == "/start" and isinstance(body, dict) and set(body) == {"level"}:
            if not isinstance(body["level"], str):
                raise ValueError("invalid practice level")
            return 200, self.start(body["level"])
        if self.sealed or self.failed or not self.remaining:
            raise ValueError("practice is closed")
        target = re.fullmatch(r"/episodes/(\d+)/(observe|status|submit)", path)
        if not target or self.process is None or int(target[1]) != self.episode:
            raise ValueError("invalid or expired practice episode")
        if (target[2] == "submit") != (body is not None):
            raise ValueError("invalid practice request method")
        status, response = self.request("/" + target[2], body)
        if status >= 500:
            self.failed = True
        if "time_left_s" in response:
            response["time_left_s"] = self.remaining
        return status, response


class PracticeHandler(standard.Handler):
    def dispatch(self, body=None):
        try:
            code, data = self.server.practice.dispatch(self.path, body)
        except (ValueError, TypeError) as error:
            code, data = 400, {"error": str(error)}
        except (OSError, RuntimeError):
            traceback.print_exc()
            self.server.practice.failed = True
            code, data = 500, {"error": "practice simulator unavailable"}
        self.reply(code, data)

    def do_GET(self):
        self.dispatch()

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 4096:
                raise ValueError
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                raise ValueError
        except (ValueError, OSError):
            return self.reply(400, {"error": "invalid JSON request"})
        self.dispatch(body)


def main():
    levels = json.loads(Path("/srv/practice_levels.json").read_text())
    server = HTTPServer(("0.0.0.0", 8000), PracticeHandler)
    practice = server.practice = Practice(levels, int(os.environ["RCB_WALL_CLOCK_S"]), "/data")
    server.timeout = .25
    collect = stop = False

    def signal_received(which, _frame):
        nonlocal collect, stop
        if which == signal.SIGUSR1:
            collect = True
        else:
            stop = True

    signal.signal(signal.SIGTERM, signal_received)
    signal.signal(signal.SIGUSR1, signal_received)
    (practice.output / "server.pid").write_text(str(os.getpid()))
    try:
        while not stop:
            if collect or not practice.remaining:
                practice.close()
            if collect:
                (practice.output / "collection.ready").touch()
                collect = False
            server.handle_request()
    finally:
        practice.close()
        server.server_close()


if __name__ == "__main__":
    if sys.argv[1:2] == ["--episode-worker"]:
        del sys.argv[1]
        standard.Recorder = PracticeRecorder
        standard.main()
    else:
        main()
