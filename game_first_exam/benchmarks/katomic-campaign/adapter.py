"""One session, one Qt playfield, and one first-clear ledger for all 83 levels."""
import time

from PIL import Image, ImageDraw
import numpy as np

from contracts import Transition
from encoding import state_hash
from instance_schema import COUNT
from metric_rules import assembly, score
from single_board import ACTION, Adapter as Board


class Adapter(Board):
    def __init__(self, instance, assets):
        super().__init__(instance, assets)
        self.level = 1
        self.command_times = []
        self.moves = 0
        self.clears = {}
        self.boards = {}
        self.last_solved = None
        self.win_frame = None
        self._save()

    def _save(self):
        if self.level not in self.boards:
            if state_hash(self.state) != self.instance["opening_hashes"][self.level - 1]:
                raise ValueError(f"unexpected opening for level {self.level}")
            self.boards[self.level] = {"level": self.level, "opening": self.state}
        # Replays never overwrite the evidence of the first win.
        if self.level not in self.clears:
            self.boards[self.level]["state"] = self.state

    def _select(self, number, restart=False):
        self._command([number, restart])
        self.level = number
        self._save()

    def _next(self):
        for offset in range(1, COUNT + 1):
            number = (self.level + offset - 1) % COUNT + 1
            if number not in self.clears:
                self._select(number)
                return

    def spec(self):
        spec = super().spec()
        spec["action_schema"] = {"type": "string", "pattern": f"{ACTION}|SKIP|RESTART|SELECT (?:[1-9]|[1-7][0-9]|8[0-3])"}
        spec["level_count"] = COUNT
        return spec

    def observe(self):
        return {**super().observe(), "level": self.level, "last_solved": self.last_solved,
                "completed": list(self.clears), "visited": sorted(self.boards),
                "level_count": COUNT, "total_moves": self.moves}

    def step(self, action):
        self.command_times.append(time.time_ns())
        self.win_frame = self.last_solved = None
        if action == "RESTART":
            self._select(self.level, restart=True)
        elif action == "SKIP":
            self._next()
        elif action.startswith("SELECT "):
            self._select(int(action.split()[1]))
        else:
            previous = self.state["moves"]
            super().step(action)
            self.moves += self.state["moves"] - previous
            self._save()
            if self.state["solved"]:
                self.last_solved = self.level
                fresh = self.level not in self.clears
                if fresh:
                    self.clears[self.level] = {"level": self.level, "step": len(self.command_times),
                                               "unix_ns": self.command_times[-1]}
                self.win_frame = super().frame()
                self._next()
                return Transition(int(fresh), self.success())
        return Transition(0)

    def success(self):
        return len(self.clears) == COUNT

    def metrics(self):
        return {"campaign_score": score(len(self.clears)), "completed_count": len(self.clears),
                "command_times_ns": self.command_times.copy(),
                "first_clears": list(self.clears.values()), "native_moves": self.moves,
                "levels": [{**entry, "assembly_score": assembly(entry["opening"], entry["state"]["board"],
                                                               level in self.clears)["assembly_score"]}
                           for level, entry in self.boards.items()]}

    def fingerprint(self):
        # Include suspended boards, but never wall-clock readings.
        saved = [[n, entry["state"]] for n, entry in sorted(self.boards.items()) if n != self.level]
        return state_hash([self.level, self.state, [*self.clears, *saved], self.moves])

    def frame(self):
        won = self.win_frame is not None
        image = Image.fromarray(self.win_frame if won else super().frame())
        draw = ImageDraw.Draw(image)
        draw.rectangle((600, 544, 799, 599), fill="#151d29")
        draw.text((612, 552), f"Level {self.last_solved or self.level}" + (" - solved" if won else ""), fill="white")
        draw.text((612, 576), f"Cleared {len(self.clears)}/{COUNT}   Moves {self.moves}", fill="white")
        return np.asarray(image)
