"""Run one persistent native Tessel game per episode."""
import copy
import json
import os
from pathlib import Path
from select import select
import subprocess

from contracts import Transition
from instance_schema import SETUPS

ACTION = r"(?:CYCLE|PLACE [0-2] [0-9]{1,4} [0-5])"
HERE = Path(__file__).resolve().parent


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        atlas, colors, seed, initial = SETUPS[instance["family"]]
        self.settings = {"atlas": atlas, "colors": colors, "seed": seed}
        native = Path(os.environ.get("TESSEL_NATIVE", "/srv/native"))
        replay = os.environ.get("TESSEL_REPLAY")
        self.replay = Path(replay) if replay else None
        self.actions = []
        if self.replay:
            self.viewer = (HERE / "replay.html").read_text().replace(
                "__VIEWER__", (native / "viewer.js").read_text(),
            )
        self.process = subprocess.Popen(
            ["node", str(native / "bridge.mjs"), json.dumps(self.settings)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
        )
        try:
            self.read_state()
            if self.state["remaining_tiles"] != initial or self.state["points"] != 0:
                raise ValueError("unexpected Tessel initial deck or score")
            self.record()
        except BaseException:
            self.close()
            raise

    def read_state(self):
        if not select([self.process.stdout], [], [], 10)[0]:
            raise TimeoutError("Tessel engine did not reply")
        self.state = json.loads(self.process.stdout.readline())
        self.hash = self.state.pop("hash")

    def record(self):
        if self.replay:
            try:
                self.replay.parent.mkdir(parents=True, exist_ok=True)
                temporary = self.replay.with_suffix(".tmp")
                episode = json.dumps({"settings": self.settings, "actions": self.actions})
                temporary.write_text(self.viewer.replace("__EPISODE__", episode), encoding="utf-8")
                temporary.replace(self.replay)
            except OSError:
                # Missing visualization must not change the native score.
                self.replay = None

    def spec(self):
        return {"adapter_version": self.instance["adapter_version"], "capabilities": self.instance["capabilities"],
                "action_schema": {"type": "string", "pattern": ACTION, "max_length": 14}}

    def observe(self):
        return copy.deepcopy(self.state)

    def step(self, action):
        before = self.state["points"]
        self.process.stdin.write(action + "\n")
        self.process.stdin.flush()
        self.read_state()
        self.actions.append(action)
        self.record()
        return Transition(self.state["points"] - before, self.success())

    def metrics(self):
        return {"actions": self.actions.copy(), "native_points": self.state["points"], "remaining_tiles": self.state["remaining_tiles"]}

    def success(self):
        return self.state["remaining_tiles"] == 0

    def fingerprint(self):
        return self.hash

    def frame(self):
        return None  # The original Tessel SVG renderer is bundled in the offline replay.

    def close(self):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.process.stdout.close()
