"""Step the upstream MazeBench runtime once per accepted game command."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from contracts import Transition
from encoding import state_hash
from instance_schema import CAPABILITIES, GEMS, validate

PATTERN = r"up|down|left|right|undo|reset|camera (?:up|down|left|right)|room [A-P]x[A-P]"


class Adapter:
    def __init__(self, instance, assets=None):
        validate(instance)
        self.credits = []
        self.rejected = 0
        self.run = tempfile.TemporaryDirectory(prefix="mazebench-")
        self.engine = None
        try:
            self.engine = subprocess.Popen([
                "node", str(Path(__file__).with_name("bridge.mjs")), self.run.name,
                instance["start_room"],
            ], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
            self._receive()
        except BaseException:
            self.close()
            raise

    def _receive(self):
        line = self.engine.stdout.readline()
        if not line:
            raise RuntimeError("MazeBench engine exited without an observation")
        message = json.loads(line)
        self.view = message["observation"]
        self.image = message.get("image")
        if bool(self.image) != (os.environ.get("GAME_DIRECT_VIEW") == "direct_vlm"):
            raise RuntimeError("MazeBench renderer/view mismatch")
        self.native_hash = message["hash"]
        if self.view["gems_total"] != GEMS:
            raise ValueError("unexpected native gem target")

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": dict(CAPABILITIES),
                "action_schema": {"type": "string", "pattern": PATTERN, "max_length": 16},
                "observation": ("Current room 3D PNG, camera and progress" if self.image else
                                "Current room ASCII, camera, player, visited rooms and gem counts")}

    def observe(self):
        if self.image:
            public = ("room", "camera", "game_status", "action_count", "gems_collected",
                      "gems_total", "visited_rooms", "rooms_visited", "error", "last")
            return {**{k: deepcopy(self.view[k]) for k in public}, "image_png_base64": self.image}
        return deepcopy(self.view)

    def step(self, action):
        before = self.view
        self.engine.stdin.write(action + "\n")
        self.engine.stdin.flush()
        self._receive()
        if self.view["error"]:
            self.rejected += 1
            return Transition(0.0)
        if self.view["action_count"] != before["action_count"] + 1:
            raise RuntimeError("MazeBench command counter mismatch")
        gain = self.view["gems_collected"] - before["gems_collected"]
        if gain:
            self.credits.append([self.view["action_count"], gain])
        return Transition(float(gain), self.success())

    def fingerprint(self):
        return state_hash([self.native_hash, self.view["camera"], self.view["visited_rooms"],
                           self.view["action_count"], self.rejected])

    def success(self):
        return self.view["game_status"] == "won"

    def metrics(self):
        return {**{k: self.view[k] for k in ("gems_collected", "rooms_visited", "action_count", "game_status")},
                "credits": deepcopy(self.credits), "rejected_commands": self.rejected}

    def frame(self):
        # Audit only. Draw the actual player-facing ASCII layer at fixed cell positions.
        view = self.view
        image = Image.new("RGB", (544, 704), "#101921")
        draw = ImageDraw.Draw(image)
        draw.text((16, 9), f"MazeBench     {view['room']}      {view['gems_collected']}/100 gems"
                  f"      move {view['action_count']}      {view['game_status']}", fill="#ecf6ff")
        font = ImageFont.load_default()
        palette = {"G": "#ffcc55", "P": "#65f9cb", "A": "#547080", "a": "#385264"}
        for y, row in enumerate(view["level"].splitlines()):
            for x, c in enumerate(row):
                if c != " ":
                    draw.text((16 + 8*x, 36 + 10*y), c, fill=palette.get(c, "#abbdd2"), font=font)
        return np.asarray(image)

    def close(self):
        if self.engine is not None:
            self.engine.stdin.close()
            try:
                self.engine.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.engine.kill()
                self.engine.wait()
            self.engine.stdout.close()
            self.engine = None
        self.run.cleanup()
