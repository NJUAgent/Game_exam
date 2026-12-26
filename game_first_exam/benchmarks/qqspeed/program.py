"""Shared practice and official execution path."""

import json
import os
import select
import subprocess
import sys
import time

from adapter import ROOT, ZERO, action


class SandboxStartupError(RuntimeError):
    """No entrant code has run. Invalidate the environment, including in a shared race."""


class PolicyError(Exception):
    pass


def validate(bundle):
    if not isinstance(bundle, dict) or set(bundle) - {
        "manifest.json",
        "driver.js",
        "params.json",
        "actions.json",
    }:
        raise ValueError("files")
    if (
        not isinstance(bundle.get("manifest.json"), dict)
        or type(bundle["manifest.json"].get("version")) is not int
    ):
        raise ValueError("manifest")
    mode = bundle["manifest.json"].get("mode")
    if mode not in ("actions", "driver") or bundle["manifest.json"] != {
        "mode": mode,
        "version": 1,
    }:
        raise ValueError("manifest")
    if not isinstance(bundle.get("params.json", {}), dict):
        raise ValueError("params")
    if mode == "actions" or "actions.json" in bundle:
        actions = bundle.get("actions.json")
        if not isinstance(actions, list) or not 1 <= len(actions) <= 18181:
            raise ValueError("sequence length")
        for a in actions:
            action(a)
    if mode == "driver" or "driver.js" in bundle:
        source = bundle.get("driver.js")
        if not isinstance(source, str) or not 1 <= len(source.encode()) <= 262144:
            raise ValueError("driver")
    return mode


class Driver:
    def __init__(self, bundle):
        options = (
            dict(user=65534, group=65534, extra_groups=[]) if os.getuid() == 0 else {}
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
        except OSError as exc:
            raise SandboxStartupError("cannot launch trusted runtime") from exc
        try:
            try:
                # A missing script, import failure or timeout here belongs to the judge.
                if self.exchange(b"") != b"runtime-ready\n":
                    raise SandboxStartupError("unexpected runtime handshake")
            except PolicyError as exc:
                raise SandboxStartupError("trusted runtime did not initialize") from exc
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
                line = self.p.stdout.readline(4098)
                if line.endswith(b"\n"):
                    return line
        except OSError:
            pass
        raise PolicyError

    def next(self, game):
        data = str(game.ticks).encode() + b"\n"
        reply = self.exchange(data)
        if reply == b'"view"\n':
            reply = self.exchange(
                b"image\n" + game.image().resize((480, 270)).tobytes()
            )
        try:
            out = json.loads(reply)
            if type(out) == int:
                return [action(out)]
            if not isinstance(out, list) or not 1 <= len(out) <= 512:
                raise PolicyError()
            return list(map(action, out))
        except (ValueError, TypeError, RecursionError) as exc:
            raise PolicyError from exc

    def close(self):
        self.p.kill()
        self.p.wait()
        self.p.stdin.close()
        self.p.stdout.close()


def run(game, bundle, sink=None, stop=lambda: False):
    """Admit batches up to and including 900 s. An admitted batch runs to completion."""
    mode = validate(bundle)
    driver = None
    start = time.monotonic()
    try:
        if mode == "driver":
            driver = Driver(bundle)
        else:
            sequence = bundle["actions.json"]
        while game.status == "running" and not stop():
            if time.monotonic() - start > 900:
                raise PolicyError("wall_timeout")
            if driver:
                before = time.monotonic()
                rendered = game.render_s
                actions = driver.next(game)
                game.driver_s += max(0, time.monotonic() - before - (game.render_s - rendered))
                if stop():
                    break
                if time.monotonic() - start > 900:
                    raise PolicyError("wall_timeout")
                game.advance(actions, sink)
            else:
                batch = sequence[game.ticks : game.ticks + 250]
                game.advance(batch or [ZERO] * 250, sink)
    except PolicyError as error:
        game.failure = str(error) or "driver_error"
        game.status = "policy_error"
    finally:
        if driver:
            driver.close()
