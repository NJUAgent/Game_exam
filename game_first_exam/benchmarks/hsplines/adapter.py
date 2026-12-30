"""Action-stepped Hallucinating Splines. Never ask the engine to service a read."""
import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import select
import subprocess
import time

import numpy as np

from contracts import Capabilities, Transition

X = r"(?:[0-9]|[1-9][0-9]|1[01][0-9])"
Y = r"(?:[0-9]|[1-9][0-9])"
PERCENT = rf"(?:{Y}|100)"
TOOLS = ("residential|commercial|industrial|coal|nuclear|fire|police|port|airport|stadium|"
         "road|rail|wire|park|bulldozer")
ITEM = rf"(?:{TOOLS}) {X} {Y}(?: (?:b|r|p|br|bp|rp|brp))?"
NETWORK = rf"(?:road|rail|wire) {X} {Y}"
PATTERN = (rf"place {ITEM}|batch {ITEM}(?:;{ITEM}){{0,49}}|line {NETWORK} {X} {Y}|"
           rf"rect {NETWORK} (?:[1-9]|[1-9][0-9]|1[01][0-9]|120) (?:[1-9]|[1-9][0-9]|100)|"
           rf"tax (?:[0-9]|1[0-9]|20)|budget {PERCENT} {PERCENT} {PERCENT}|advance (?:[1-9]|1[0-9]|2[0-4])")


class Adapter:
    def __init__(self, instance, assets=None):
        self.limit = instance["horizon_months"]
        self.months = 0
        home = Path(os.environ.get("HSPLINES_HOME", "/opt/hsplines"))
        self.proc = subprocess.Popen([home / "node", home / "bridge.cjs", str(instance["seed"])],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
        try:
            self._receive()
        except Exception:
            self.close()
            raise

    def _receive(self):
        deadline = time.monotonic() + 15
        data = bytearray()
        while not data.endswith(b"\n"):
            if not select.select([self.proc.stdout], [], [], max(0, deadline - time.monotonic()))[0]:
                raise TimeoutError("city worker stalled")
            part = self.proc.stdout.read(65536)
            if not part or len(data) + len(part) > 2_000_000:
                raise RuntimeError("invalid city worker response")
            data.extend(part)
        state = json.loads(data)
        stats = state["stats"]
        if (stats["cityTime"] != 4 * self.months or (state["width"], state["height"]) != (120, 100)
                or any(type(stats[k]) is not int for k in ("population", "funds", "score"))
                or len(base64.b64decode(state["map"], validate=True)) != 24000):
            raise ValueError("unexpected native snapshot")
        state["months_remaining"] = self.limit - self.months
        self.state = state

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": PATTERN, "max_length": 1600}}

    def observe(self):
        return copy.deepcopy(self.state)

    def step(self, action):
        if self.success() or self.state["zero_funds_months"] >= 12 or not re.fullmatch(PATTERN, action):
            raise ValueError("invalid city command or closed city")
        before = self.state["stats"]["population"]
        if action.startswith("advance "):
            months = min(self.limit - self.months, int(action.split()[1]))
            action = f"advance {months}"
            self.months += months
        self.proc.stdin.write((action + "\n").encode("ascii"))
        self._receive()
        ended = self.months == self.limit or self.state["zero_funds_months"] >= 12
        return Transition(self.state["stats"]["population"] - before, ended)

    def success(self):
        return self.months == self.limit and self.state["zero_funds_months"] < 12

    def metrics(self):
        stats = self.state["stats"]
        zero = self.state["zero_funds_months"]
        return {"population": stats["population"], "city_score": stats["score"], "funds": stats["funds"],
                "months": self.months, "zero_funds_months": zero, "bankrupt": zero >= 12,
                "horizon_completed": self.success(), "native_stats": copy.deepcopy(stats)}

    def fingerprint(self):
        return hashlib.sha256(json.dumps(self.state, sort_keys=True, allow_nan=False).encode()).hexdigest()

    def frame(self):
        tiles = np.frombuffer(base64.b64decode(self.state["map"]), dtype="<u2").reshape(100, 120)
        palette = np.array([[201, 204, 149], [44, 126, 176], [38, 102, 64], [170, 90, 66],
                            [76, 79, 86], [239, 204, 66], [123, 99, 83], [106, 192, 101],
                            [88, 149, 218], [231, 160, 74], [156, 110, 168]], dtype=np.uint8)
        rgb = palette[np.digitize(tiles, [2, 21, 44, 64, 208, 224, 240, 423, 612, 693])]
        return rgb.repeat(4, 0).repeat(4, 1)

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=1)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
