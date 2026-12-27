"""Coordinate controls for the original inventory and optical calculation."""
from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from spectator import draw

HERE = Path(__file__).resolve().parent
# The original ThinMirror and ThinSplitter rotate through four 45-degree
# settings. An item dragged from stock always starts in setting zero.
ROTATIONS = {"mirror": "=/|\\", "splitter": "~+:-", "glass": "g"}
KINDS = {symbol: kind for kind, cycle in ROTATIONS.items() for symbol in cycle}
POINT = r"-?[0-9]{1,2} -?[0-9]{1,2}"
ACTION = rf"(?:fire|place (?:mirror|splitter|glass) {POINT}|(?:rotate|return) {POINT}|move {POINT} {POINT})"


class Board:
    """Apply the grid effects of a single stock drag, tile drag or click."""

    def __init__(self, recipe):
        self.fixed = recipe["grid"].copy()
        self.grid = list(map(list, self.fixed))
        self.stock = recipe["stock"].copy()

    def inside(self, x, y):
        return 0 <= y < len(self.grid) and 0 <= x < len(self.grid[y])

    def rows(self):
        return ["".join(row) for row in self.grid]

    def edit(self, action):
        command, *args = action.split()
        if command == "place":
            kind = args[0]
            x, y = map(int, args[1:])
            if not self.inside(x, y) or self.grid[y][x] != "." or self.stock[kind] == 0:
                return False
            self.stock[kind] -= 1
            self.grid[y][x] = ROTATIONS[kind][0]
            return True

        x, y = map(int, args[:2])
        if not self.inside(x, y) or self.fixed[y][x] != "." or self.grid[y][x] == ".":
            return False
        symbol = self.grid[y][x]
        kind = KINDS[symbol]
        u, v = map(int, args[2:]) if command == "move" else (x, y)
        if command == "return" or not self.inside(u, v):
            self.stock[kind] += 1
            self.grid[y][x] = "."
        elif (x, y) == (u, v):
            # The browser also treats a drag back to the same cell as a click.
            cycle = ROTATIONS[kind]
            self.grid[y][x] = cycle[(cycle.index(symbol) + 1) % len(cycle)]
        elif self.grid[v][u] == ".":
            self.grid[v][u] = symbol
            self.grid[y][x] = "."
        else:
            return False
        return True


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.boards = json.loads((HERE / "boards.json").read_text())[self.family]
        self.limit = instance["max_steps"]
        self.tick = 0
        self.cleared = []
        self.load_board()
        self.proc = subprocess.Popen(["node", str(HERE / "engine.mjs")], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, text=True)

    def load_board(self):
        self.index = len(self.cleared)
        self.board = Board(self.boards[self.index])
        self.reading = None

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": ACTION}}

    def observe(self):
        return {"map": self.index + 1, "total": len(self.boards), "cleared": len(self.cleared),
                "grid": self.board.rows(), "fixed": self.board.fixed.copy(), "stock": self.board.stock.copy(),
                "reading": deepcopy(self.reading), "tick": self.tick,
                "status": "WIN" if self.success() else "NEXT" if self.index < len(self.cleared) else "PLAY"}

    def step(self, action):
        if self.success() or self.tick >= self.limit or type(action) is not str or not re.fullmatch(ACTION, action):
            raise ValueError("Invalid optical command")
        previous = len(self.cleared)
        self.tick += 1
        if self.index < len(self.cleared):
            if action == "fire":
                self.load_board()
        elif action == "fire":
            self.proc.stdin.write(json.dumps(self.board.rows()) + "\n")
            self.proc.stdin.flush()
            self.reading = json.loads(self.proc.stdout.readline())
            if self.reading["won"]:
                self.cleared.append({"detected": [hit["probability"] for hit in self.reading["hits"]],
                                     "forbidden": self.reading["forbidden"], "step": self.tick})
        elif self.board.edit(action):
            self.reading = None
        return Transition((len(self.cleared) - previous) / len(self.boards), policy_stop=self.success())

    def metrics(self):
        return {"family": self.family, "win": int(self.success()), "tick": self.tick,
                "cleared": deepcopy(self.cleared), "fraction_cleared": len(self.cleared) / len(self.boards)}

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
