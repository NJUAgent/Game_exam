"""Shared practice and official execution path."""

import json
import os
import select
import subprocess
import sys
import time

from adapter import ROOT
from metric_rules import ZERO, action, validate


class PolicyError(Exception):
    pass


class RuntimeStartupError(RuntimeError):
    """The trusted interpreter failed before accepting any contestant code."""


class Driver:
    def __init__(self, bundle):
        options = (
            {"user": 65534, "group": 65534, "extra_groups": []}
            if os.getuid() == 0
            else {}
        )
        try:
            self.p = subprocess.Popen(
                [sys.executable, "-I", str(ROOT / "sandbox.py")],
                cwd="/tmp",
                env={},
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                **options,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise RuntimeStartupError("cannot start driver runtime") from exc
        try:
            # No user data crosses the pipe until QuickJS and its limits are ready.
            try:
                if (
                    not select.select([self.p.stdout], [], [], 3)[0]
                    or os.read(self.p.stdout.fileno(), 1024) != b"runtime_ready\n"
                ):
                    raise RuntimeStartupError("driver runtime not ready")
            except OSError as exc:
                raise RuntimeStartupError("driver startup pipe failed") from exc
            if self.exchange(json.dumps(bundle).encode() + b"\n") != b"ready\n":
                raise PolicyError
        except BaseException:
            self.close()
            raise

    def exchange(self, data):
        try:
            self.p.stdin.write(data)
            self.p.stdin.flush()
            if select.select([self.p.stdout], [], [], 3)[0]:
                line = self.p.stdout.readline(1024)
                if line.endswith(b"\n"):
                    return line
        except OSError:
            pass
        raise PolicyError

    def next(self, game):
        data = str(game.ticks).encode() + b"\n"
        reply = self.exchange(data)
        if reply == b"frame\n":
            reply = self.exchange(game.image().tobytes())
        try:
            return action(json.loads(reply))
        except (ValueError, TypeError, RecursionError) as exc:
            raise PolicyError from exc

    def close(self):
        self.p.kill()
        self.p.wait()
        self.p.stdin.close()
        self.p.stdout.close()


def run(game, bundle, sink=None, stop=lambda: False):
    mode = validate(bundle)
    driver = None
    start = time.monotonic()
    rendering = getattr(game, "render_seconds", 0.0)
    try:
        if mode == "driver":
            driver = Driver(bundle)
        else:
            sequence = bundle["actions.json"]
        while game.status == "running" and not stop():
            if (
                time.monotonic()
                - start
                - (getattr(game, "render_seconds", 0.0) - rendering)
                > 120
            ):
                raise TimeoutError("simulation watchdog")
            if driver:
                game.advance([driver.next(game)], sink)
            else:
                batch = sequence[game.ticks : game.ticks + 250]
                game.advance(batch or [ZERO] * 250, sink)
    except PolicyError:
        game.status = "policy_error"
    finally:
        if driver:
            driver.close()
