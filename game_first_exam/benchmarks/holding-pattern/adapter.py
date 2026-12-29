"""Submit one immutable tower program to the isolated native simulation."""
import base64
import binascii
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zlib

from contracts import Transition
from instance_schema import ASSIGNMENTS, dispatch_score, target_met

MAX_ACTION = 3900  # Leaves room for the common JSON envelope and the maximum request ID.
MAX_SOURCE = 32 * 1024
HERE = Path(__file__).resolve().parent


def decode(action):
    compressed = base64.b64decode(action, validate=True)
    decoder = zlib.decompressobj()
    source = decoder.decompress(compressed, MAX_SOURCE + 1)
    if not source or len(source) > MAX_SOURCE or not decoder.eof or decoder.unused_data:
        raise ValueError("expected one complete, bounded zlib stream")
    return source.decode("utf-8")


class Adapter:
    def __init__(self, instance, assets):
        self.instance = instance
        self.native = Path(os.environ.get("HOLDING_PATTERN_NATIVE", HERE / "native"))
        self.replay = os.environ.get("HOLDING_PATTERN_REPLAY", "")
        self.scenario = self.engine("scenario")
        flights = self.scenario["schedule"]
        _, seed, arrivals, departures, last = ASSIGNMENTS[instance["family"]]
        if (self.scenario["seed"] != seed or len(flights) != arrivals + departures
                or sum(f["kind"] == "arrival" for f in flights) != arrivals
                or max(f["t"] for f in flights) != last):
            raise ValueError("upstream schedule does not match frozen assignment")
        self.status, self.result, self.source_hash = "not_submitted", None, None

    def engine(self, mode, source=""):
        run = subprocess.run(
            ["node", str(HERE / "engine.cjs"), mode, str(self.native), self.instance["assignment"], self.replay],
            input=source, capture_output=True, encoding="utf-8", timeout=25, check=True,
        )
        return json.loads(run.stdout)

    def spec(self):
        return {
            "adapter_version": self.instance["adapter_version"], "capabilities": self.instance["capabilities"],
            "action_schema": {"type": "string", "pattern": r"[A-Za-z0-9+/]+={0,2}", "max_length": MAX_ACTION},
            "source_format": "base64(zlib(utf8(MyTower.js)))", "max_source_bytes": MAX_SOURCE,
        }

    def observe(self):
        return {**self.scenario, "penalty_limit": self.instance["penalty_limit"],
                "status": self.status, "result": self.result}

    def step(self, action):
        try:
            source = decode(action)
        except (ValueError, binascii.Error, zlib.error):
            self.status = "invalid_source"
        else:
            self.source_hash = hashlib.sha256(source.encode()).hexdigest()
            response = self.engine("run", source)
            self.status, self.result = response["status"], response["result"]
        if self.result is None:
            return Transition(0, False, False)
        truncated = self.result["unfinished"] > 0
        return Transition(-self.result["score"], not truncated, truncated)

    def success(self):
        return target_met(self.status, self.result, self.instance["penalty_limit"])

    def metrics(self):
        return {"dispatch_score": dispatch_score(self.status, self.result, self.instance["penalty_limit"]),
                "target_met": int(self.success()), "controller_status": self.status,
                "controller_sha256": self.source_hash, "native_result": self.result}

    def fingerprint(self):
        state = [self.scenario, self.metrics()]
        return hashlib.sha256(json.dumps(state, sort_keys=True, allow_nan=False).encode()).hexdigest()

    def frame(self):
        return None  # The simulator records the original radar snapshots for HTML playback.

    def close(self):
        pass
