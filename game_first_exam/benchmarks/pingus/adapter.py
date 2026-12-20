"""Issue scheduled commands to the original Pingus Server."""
import os
import re
import subprocess
from pathlib import Path

from contracts import Capabilities, Transition
from encoding import state_hash
from maps import MAPS

DATA = Path("/tmp/pingus-0.7.6/data")
COMMAND = (r"finish|[0-9]{1,5}(?: [0-9]{1,2} "
           r"(?:digger|miner|bridger|climber|jumper|blocker|slider|floater|bomber))?")


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        name, self.quota, self.total = MAPS[self.family]
        self.tick = 0
        self.proc = subprocess.Popen(
            ["exam-pingus", "-w", "-s", "-m", "-d", str(DATA), str(DATA / "levels" / (name + ".pingus"))],
            env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"),
            text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.read()
        self.available = set(self.state["skills"])

    def read(self):
        for line in self.proc.stdout:
            if line.startswith("@exam "):
                frame, done, rescued, lost, total, quota, w, h, limit = map(int, line.split()[1:])
                if (total, quota) != (self.total, self.quota):
                    raise RuntimeError("Unexpected Pingus level")
                self.state = dict(frame=frame, over=bool(done), rescued=rescued, lost=lost,
                                  total=total, quota=quota, width=w, height=h, limit=limit,
                                  skills={}, objects=[], birds=[], grid=[])
                break
        else:
            raise RuntimeError("Pingus did not supply a frame")
        for line in self.proc.stdout:
            kind, *data = line.split()
            if kind == "@end":
                return
            if kind == "row":
                self.state["grid"].append(data[0])
            if kind == "object":
                self.state["objects"].append([data[0], int(data[1]), int(data[2])])
            if kind == "bird":
                self.state["birds"].append([*map(int, data[:4]), data[4]])
            if kind == "skill":
                self.state["skills"][data[0]] = int(data[1])
        raise RuntimeError("Pingus supplied an incomplete frame")

    def advance(self, count, pid=-1, skill="wait"):
        self.proc.stdin.write(f"{count} {pid} {skill}\n")
        self.proc.stdin.flush()
        self.read()

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": COMMAND}}

    def step(self, action):
        if self.state["over"] or not re.fullmatch(COMMAND, action):
            raise ValueError("Invalid or late instruction")
        old = self.score()
        self.tick += 1
        args = action.split()
        time = self.state["limit"] if action == "finish" else int(args[0])
        if time >= self.state["frame"]:
            if time > self.state["frame"]:
                self.advance(time - self.state["frame"])
            if len(args) == 3 and not self.state["over"] and args[2] in self.available:
                self.advance(0, int(args[1]), args[2])
        return Transition(self.score() - old, self.state["over"])

    def observe(self):
        return self.state

    def success(self):
        return self.state["rescued"] >= self.quota

    def score(self):
        return min(1.0, self.state["rescued"] / self.quota)

    def metrics(self):
        return {"family": self.family, "win": int(self.success()), "tick": self.tick,
                "fraction_rescued": self.score(),
                **{key: self.state[key] for key in ("over", "frame", "limit", "rescued", "lost", "total", "quota")}}

    def fingerprint(self):
        return state_hash([self.family, self.tick, self.state])

    def frame(self):
        from spectator import draw
        return draw(self.state)

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
