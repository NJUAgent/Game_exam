"""Shattered Pixel Dungeon navigation and scavenging on native generated floors."""
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from maps import MAPS

ACTIONS = "NW N NE W E SW S SE take wait search".split()


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.depth, self.quota = MAPS[self.family]
        self.tick = 0
        self.items = []
        self.proc = subprocess.Popen(
            ["java", "-Xmx256m", "-cp", "/libgdx/*:/opt/spd:/game/core/src/main/assets",
             "Expedition", str(instance["seed"]), str(self.depth)], cwd="/game",
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.read()

    def read(self):
        for line in self.proc.stdout:
            if line.startswith("@exam "):
                (_, position, count, exit_flag, hp, max_hp, hunger,
                 rooted, turns, pickup, name) = line.rstrip().split(maxsplit=10)
                break
        else:
            raise RuntimeError("Shattered Pixel Dungeon ended before a frame arrived")
        rows = []
        for line in self.proc.stdout:
            if line.strip() == "@end":
                break
            rows.append(line.rstrip())
        else:
            raise RuntimeError("Missing end of dungeon observation")
        if int(pickup) >= 0:
            self.items.append({"cell": int(pickup), "name": name, "step": self.tick})
        if len(self.items) != int(count):
            raise RuntimeError("Loot counter changed unexpectedly")
        self.hunger = int(hunger)
        status = "starving" if self.hunger >= 450 else "hungry" if self.hunger >= 300 else "fed"
        width = len(rows[0])
        self.state = dict(depth=self.depth, quota=self.quota, grid=rows, x=int(position) % width,
                          y=int(position) // width, stairs=bool(int(exit_flag)), taken=int(count),
                          hp=int(hp), max_hp=int(max_hp), hunger=status, rooted=bool(int(rooted)),
                          turns=float(turns), pack=[row["name"] for row in self.items])

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": ACTIONS}}

    def observe(self):
        return self.state

    def success(self):
        return self.state["hp"] > 0 and self.state["stairs"] and len(self.items) >= self.quota

    def score(self):
        if self.success():
            return 1.0
        return 0.3 * min(self.quota, len(self.items)) / max(1, self.quota)

    def step(self, action):
        if action not in ACTIONS or self.success() or self.state["hp"] == 0:
            raise ValueError("Invalid or late dungeon action")
        old = self.score()
        self.tick += 1
        self.proc.stdin.write(action + "\n")
        self.proc.stdin.flush()
        self.read()
        return Transition(self.score() - old, terminated=self.state["hp"] == 0, policy_stop=self.success())

    def metrics(self):
        return dict(family=self.family, tick=self.tick, depth=self.depth, quota=self.quota,
                    hp=self.state["hp"], max_hp=self.state["max_hp"], turns=self.state["turns"],
                    hunger=self.hunger, pickups=self.items.copy(), stairs=self.state["stairs"], win=int(self.success()),
                    expedition_score=self.score())

    def fingerprint(self):
        return state_hash([self.family, self.tick, self.state, self.items])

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
