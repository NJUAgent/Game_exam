"""Relay one native TAG episode over a private child-process pipe."""
import copy
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from contracts import Capabilities, Transition
from tag_metrics import RETURNS

CAPABILITIES = Capabilities(images=False, action_mode="text").to_dict()
TAG_HOME = Path("/opt/tag")


def bridge_command(instance, frame_path):
    return [
        "java", "-Xmx512m", "-XX:ActiveProcessorCount=1", "-cp", "/opt/tag/bridge:/opt/tag/tag.jar:/opt/tag/lib/*",
        "TagBridge", instance["env_id"], str(instance["players"]), str(instance["seat"]), str(instance["seed"]),
        str(instance["opponent_iterations"]), str(frame_path),
    ]


class Adapter:
    def __init__(self, instance, assets=None):
        self.seat = instance["seat"]
        self.tempdir = tempfile.TemporaryDirectory(prefix="tag-")
        self.frame_path = Path(self.tempdir.name) / "frame.png"
        self.process = None
        try:
            self.process = subprocess.Popen(bridge_command(instance, self.frame_path), cwd=TAG_HOME,
                                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
            self.state = self._read()
        except BaseException:
            self.close()
            raise

    def _read(self):
        line = self.process.stdout.readline()
        if not line:
            raise RuntimeError("TAG exited without sending an observation")
        return json.loads(line)

    def _send(self, command):
        self.process.stdin.write(command + "\n")
        self.process.stdin.flush()
        return self._read()

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": CAPABILITIES,
                "action_schema": {"type": "string", "pattern": "[0-9]+", "max_length": 4}}

    def observe(self):
        return copy.deepcopy({k: v for k, v in self.state.items() if k not in ("tracks", "tiebreak")})

    def step(self, action):
        if action not in {item["id"] for item in self.state["legal_actions"]}:
            raise ValueError("action is not available in this decision")
        self.state = self._send(action)
        results = self.state.get("results")
        return Transition(RETURNS[results[self.seat]] if results else 0, terminated=results is not None)

    def metrics(self):
        win = int(self.success())
        return {"win": win, "normalized_score": 100 * win,
                "native_game_status": self.state.get("game_status", "GAME_ONGOING"),
                "native_tiebreak": self.state.get("tiebreak"), "native_tracks": self.state.get("tracks"),
                "native_results": self.state.get("results"), "native_scores": self.state.get("scores")
                if "results" in self.state else None, "native_tick": self.state["tick"], "native_round": self.state["round"]}

    def success(self):
        results = self.state.get("results")
        return results is not None and results[self.seat] == "WIN_GAME"

    def fingerprint(self):
        # Stable projection, tied to the instance independently by the common final verdict.
        data = json.dumps(self.state, sort_keys=True, separators=(",", ":"), allow_nan=False)
        return hashlib.sha256(data.encode()).hexdigest()

    def frame(self):
        reply = self._send("frame")
        if not reply["frame"]:
            raise OSError(f"TAG rendering: {reply['error']}")
        with Image.open(self.frame_path) as image:
            return np.array(image.convert("RGB"))

    def close(self):
        if self.process is not None:
            if self.process.poll() is None:
                self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
            self.process.stdin.close()
            self.process.stdout.close()
        self.tempdir.cleanup()
