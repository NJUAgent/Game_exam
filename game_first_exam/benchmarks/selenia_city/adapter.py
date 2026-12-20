"""Replay submitted monthly orders in the pinned native Java referee."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from config_schema import ADAPTER_VERSION, validate_instance
from contracts import Transition
from encoding import state_hash
from instance_schema import CAPABILITIES, MONTHS

ACTION_PATTERN = r"[A-Z0-9; \-]+"
MAX_LENGTH = 4096


class Adapter:
    def __init__(self, instance, assets=None):
        validate_instance(instance)
        self._root = Path("/native" if assets is None or Path(assets) == Path("/srv") else assets).resolve()
        self._scenario = self._root / "config" / instance["env_id"]
        if sha256(self._scenario.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != instance["scenario_sha256"]:
            raise ValueError("Selenia City scenario digest mismatch")
        target = self._root / "target"
        self._class_path = os.pathsep.join(str(target / part) for part in ("classes", "test-classes", "dependency/*"))
        self._orders = []
        self._closed = False
        self._load(self._run([]), 0)

    def _run(self, orders):
        with TemporaryDirectory(prefix="selenia-") as tmp:
            commands = Path(tmp) / "orders.txt"
            result = Path(tmp) / "native.json"
            commands.write_text("".join(order + "\n" for order in orders), encoding="utf-8")
            process = subprocess.run(
                ["java", "-cp", self._class_path, "GameExamMain", str(self._scenario), str(commands), str(result)],
                cwd=self._root, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                timeout=30, encoding="utf-8",
            )
            if process.returncode != 0:
                raise RuntimeError(f"Selenia City referee failed: {process.stderr[-2000:]}")
            return json.loads(result.read_text(encoding="utf-8"))

    def _load(self, result, submitted):
        packets = result["inputs"]
        self._months = result["months_completed"]
        self._score = result["score"]
        if len(packets) == submitted + 1 and self._months == submitted and submitted < MONTHS:
            self._verdict = None
            self._input = packets[-1]
        elif len(packets) == submitted and self._months in (submitted, submitted - 1):
            self._verdict = result["referee_verdict"]
            self._input = []
        else:
            raise RuntimeError("native runner did not reach the expected decision point")

    def spec(self):
        return {
            "adapter_version": ADAPTER_VERSION, "capabilities": dict(CAPABILITIES),
            "action_schema": {"type": "string", "pattern": ACTION_PATTERN, "max_length": MAX_LENGTH},
            "actions": "One native output line per month, e.g. WAIT. Separate commands with semicolons.",
            "observation": "The official monthly input lines, in the original order.",
        }

    def observe(self):
        return {"month": len(self._orders) + 1 if self._input else None, "input_lines": list(self._input)}

    def step(self, action):
        if self._closed or self._verdict is not None:
            raise ValueError("Selenia City episode closed")
        if not isinstance(action, str) or len(action) > MAX_LENGTH or not re.fullmatch(ACTION_PATTERN, action):
            raise ValueError("expected a single native order line")
        orders = self._orders + [action]
        previous_score = self._score
        self._load(self._run(orders), len(orders))
        self._orders = orders
        return Transition(float(self._score - previous_score), terminated=self._verdict is not None)

    def success(self):
        return self._verdict == 1

    def metrics(self):
        return {"native_score": self._score, "months_completed": self._months, "referee_verdict": self._verdict}

    def fingerprint(self):
        return state_hash({"orders": self._orders, "native": self.metrics(), "observation": self.observe()})

    def frame(self):
        from scoreboard import scoreboard
        return scoreboard("selenia_city", self)

    def close(self):
        self._closed = True
