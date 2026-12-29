"""Action-stepped controller for the native Lix single-player engine."""

import base64
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
from PIL import Image

from contracts import Transition
from metric_rules import rescue_score

ACTION = r"(?:WAIT (?:[1-9]|1[0-5])|ASSIGN [A-Z][A-Z0-9]{0,15} (?:0|[1-9][0-9]{0,2}))"


class Adapter:
    def __init__(self, instance, assets):
        self.instance = instance
        level = (Path(assets) / "level.txt").read_bytes()
        self.level_hash = hashlib.sha256(level).hexdigest()
        if self.level_hash != instance["asset_sha256"]["level.txt"]:
            raise ValueError("frozen Lix level mismatch")
        engine = Path(os.environ.get("LIX_HOME", "/opt/lix")).resolve()
        self.workspace = tempfile.TemporaryDirectory(prefix="lix-")
        self.process = None
        try:
            work = Path(self.workspace.name)
            for folder in ("data", "images"):
                (work / folder).symlink_to(engine / folder, target_is_directory=True)
            level_path = Path("levels/single/exam/level.txt")
            (work / level_path).parent.mkdir(parents=True)
            (work / level_path).write_bytes(level)
            self.png_path = work / "frame.png"
            self.replay_path = work / "replay.txt"
            self.replay_output = os.environ.get("LIX_REPLAY_PATH")
            self.process = subprocess.Popen(
                [engine / "bin/lix", "--exam", level_path, self.png_path],
                cwd=work, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
            )
            self.state = self._read_state()
            self.png = self.png_path.read_bytes()
            self._publish_replay()
        except BaseException:
            self.close()
            raise

    def _read_state(self):
        for line in self.process.stdout:
            if line.startswith("EXAM "):
                return json.loads(line[5:])
        raise RuntimeError("native Lix engine stopped responding")

    def _publish_replay(self):
        replay = self.replay_path.read_bytes()
        if self.replay_output:
            output = Path(self.replay_output)
            temporary = output.with_suffix(".tmp")
            temporary.write_bytes(replay)
            temporary.replace(output)

    def spec(self):
        return {
            "adapter_version": self.instance["adapter_version"],
            "capabilities": self.instance["capabilities"],
            "action_schema": {"type": "string", "pattern": ACTION, "max_length": 27},
            "initial": self.instance["initial"],
            "required": self.instance["required"],
            "skill_budget": self.state["skills"].copy(),
            "ticks_per_second": 15,
        }

    def observe(self):
        return {
            **copy.deepcopy(self.state),
            "initial": self.instance["initial"],
            "required": self.instance["required"],
            "image_png_base64": base64.b64encode(self.png).decode("ascii"),
        }

    def step(self, action):
        if self.state["done"] or re.fullmatch(ACTION, action) is None:
            raise ValueError("invalid Lix command or closed episode")
        before = self.state["saved"]
        self.process.stdin.write(action + "\n")
        self.process.stdin.flush()
        self.state = self._read_state()
        if self.state["accepted"]:
            self.png = self.png_path.read_bytes()
            if action.startswith("ASSIGN "):
                self._publish_replay()
        return Transition(self.state["saved"] - before, terminated=self.state["done"])

    def metrics(self):
        metrics = {
            **{key: self.state[key] for key in ("saved", "in_hatch", "out", "skills_used", "tick")},
            "success": int(self.success()),
        }
        metrics["rescue_score"] = rescue_score(metrics["saved"], self.instance["required"])
        return metrics

    def success(self):
        return self.state["solved"]

    def fingerprint(self):
        # The frozen start binds the level and native state independently of the
        # platform's Allegro/libpng encoder. Later hashes include mutable terrain.
        state = {key: value for key, value in self.state.items() if key != "accepted"}
        snapshot = [self.level_hash, state]
        if state["tick"] != 45:
            snapshot.append(hashlib.sha256(self.png).hexdigest())
        return hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def frame(self):
        with Image.open(io.BytesIO(self.png)) as image:
            return np.asarray(image.convert("RGB"))

    def close(self):
        if self.process is not None:
            process, self.process = self.process, None
            process.stdin.close()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            finally:
                process.stdout.close()
        self.workspace.cleanup()
