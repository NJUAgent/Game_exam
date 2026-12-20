"""One native controller request corresponds to a single grid decision."""
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from spectator import draw
from instance_schema import level_number


class Adapter:
    def __init__(self, instance, assets=None):
        self.level = level_number(instance["family"])
        root = Path(os.environ.get("RND_ROOT", "/opt/rnd"))
        (root / "user/Documents").mkdir(exist_ok=True, parents=True)
        self.process = subprocess.Popen(
            ["./rocksndiamonds_headless", "-controller", "pipe", "-levelset", "classic_boulderdash",
             "-loadlevel", str(self.level)], cwd=root, env={**os.environ, "HOME": str(root / "user")},
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.tick = 0
        self.read_board()

    def read_board(self):
        for line in self.process.stdout:
            if line.strip() in ("WIN", "LOSS"):
                self.status = line.strip()
                return
            if line.startswith("BOARD "):
                w, h, x, y, needed, *tiles = map(int, line.split()[1:])
                self.board = {"width": w, "height": h, "player": [x, y], "needed": needed, "tiles": tiles}
                self.status = "PLAY"
                return
        raise RuntimeError("Native controller closed before reporting a result")

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": ["up", "left", "down", "right", "noop"]}}

    def observe(self):
        return dict(self.board, status=self.status, tick=self.tick)

    def step(self, action):
        print(action, file=self.process.stdin, flush=True)
        self.tick += 1
        self.read_board()
        return Transition(int(self.success()), self.status != "PLAY")

    def success(self):
        return self.status == "WIN"

    def metrics(self):
        return {"win": int(self.success()), "status": self.status, "tick": self.tick, "level": self.level}

    def fingerprint(self):
        return state_hash([self.level, self.observe()])

    def frame(self):
        return draw(self.observe())

    def close(self):
        self.process.stdin.close()
        self.process.stdout.close()
        self.process.wait(timeout=5)
