"""Expose the upstream probability solver through a finite set of optical sockets."""
import json
import string
import subprocess
from pathlib import Path

from contracts import Capabilities, Transition
from encoding import state_hash
from spectator import draw

HERE = Path(__file__).resolve().parent
CYCLES = {"M": "./\\", "P": ".+-", "G": ".g"}


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.boards = json.loads((HERE / "boards.json").read_text())[self.family]
        maximum = max(sum(c in CYCLES for row in board for c in row) for board in self.boards)
        self.actions = ["fire", *string.ascii_lowercase[:maximum]]
        self.tick = 0
        self.cleared = []
        self.load_board()
        self.proc = subprocess.Popen(["node", str(HERE / "engine.mjs")], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, text=True)

    def load_board(self):
        self.index = len(self.cleared)
        rows = self.boards[self.index]
        self.grid = [list(row.replace("*", "+").replace("!", "-").replace("o", "g")) for row in rows]
        self.sockets = {}
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c in CYCLES:
                    key = string.ascii_lowercase[len(self.sockets)]
                    self.sockets[key] = (x, y, c)
                    self.grid[y][x] = "."
        self.reading = None

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": self.actions}}

    def rows(self):
        return ["".join(row) for row in self.grid]

    def observe(self):
        return {"map": self.index + 1, "total": len(self.boards), "cleared": len(self.cleared),
                "grid": self.rows(), "sockets": {k: list(v) for k, v in self.sockets.items()},
                "reading": self.reading, "tick": self.tick,
                "status": "WIN" if self.success() else "NEXT" if self.index < len(self.cleared) else "PLAY"}

    def step(self, action):
        if self.success() or action not in self.actions:
            raise ValueError("Invalid optical command")
        previous = len(self.cleared)
        self.tick += 1
        if self.index < len(self.cleared):
            if action == "fire":
                self.load_board()
        elif action == "fire":
            self.proc.stdin.write(json.dumps(self.rows()) + "\n")
            self.proc.stdin.flush()
            self.reading = json.loads(self.proc.stdout.readline())
            if self.reading["won"]:
                self.cleared.append({"detected": [hit["probability"] for hit in self.reading["hits"]],
                                     "forbidden": self.reading["forbidden"], "step": self.tick})
        elif action in self.sockets:
            x, y, kind = self.sockets[action]
            cycle = CYCLES[kind]
            self.grid[y][x] = cycle[(cycle.index(self.grid[y][x]) + 1) % len(cycle)]
            self.reading = None
        return Transition((len(self.cleared) - previous) / len(self.boards), policy_stop=self.success())

    def metrics(self):
        return {"family": self.family, "win": int(self.success()), "tick": self.tick,
                "cleared": self.cleared.copy(), "fraction_cleared": len(self.cleared) / len(self.boards)}

    def success(self):
        return len(self.cleared) == len(self.boards)

    def frame(self):
        return draw(self.observe())

    def fingerprint(self):
        return state_hash([self.family, self.observe(), self.cleared])

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
