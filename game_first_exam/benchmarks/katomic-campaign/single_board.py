"""Connect one standard episode to the native Qt playfield."""
import base64
import io
import json
import subprocess

import numpy as np
from PIL import Image

from contracts import Transition
from encoding import state_hash

ACTION = r"(?:[0-9]|1[0-4]) (?:[0-9]|1[0-4]) [UDLR]"


class Adapter:
    def __init__(self, instance, assets):
        self.instance = instance
        self.native = subprocess.Popen(
            ["/opt/katomic/katomic-bridge", str(instance["level"])],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
        )
        try:
            self._read()
            self.opening = self.state
        except BaseException:
            self.close()
            raise

    def _read(self):
        raw = self.native.stdout.readline()
        if not raw:
            raise RuntimeError("KAtomic bridge exited before replying")
        response = json.loads(raw)
        self.state = response["observation"]
        self.picture = response["png"]

    def spec(self):
        return {
            "adapter_version": self.instance["adapter_version"],
            "capabilities": self.instance["capabilities"],
            "action_schema": {"type": "string", "pattern": ACTION, "max_length": 7},
        }

    def observe(self):
        return {**self.state, "board": list(self.state["board"]), "target": list(self.state["target"])}

    def _command(self, command):
        self.native.stdin.write(json.dumps(command) + "\n")
        self.native.stdin.flush()
        self._read()

    def step(self, action):
        x, y, direction = action.split()
        self._command([int(x), int(y), "UDLR".index(direction)])
        return Transition(int(self.success()), self.success())

    def success(self):
        return self.state["solved"]

    def frame(self):
        with Image.open(io.BytesIO(base64.b64decode(self.picture))) as image:
            return np.array(image.convert("RGB"))

    def close(self):
        self.native.stdin.close()
        try:
            self.native.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.native.kill()
            self.native.wait()
        finally:
            self.native.stdout.close()
