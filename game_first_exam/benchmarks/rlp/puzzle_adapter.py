"""Play native Simon Tatham games through RLP's headless Pygame frontend."""
import os
from importlib.metadata import version

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from rlp import constants
from rlp.puzzle import Puzzle

from contracts import Capabilities, Transition
from encoding import png, state_hash


class PuzzleAdapter:
    def __init__(self, instance, assets=None):
        for package, expected in instance["engine_versions"].items():
            if version(package) != expected:
                raise ValueError(f"RLP dependency version mismatch: {package}")
        self.puzzle = Puzzle(self.native_name, 512, 512,
                             f"{instance['params']}#{instance['seed']}", headless=True)
        self.midend = self.puzzle.fe.contents.me.contents
        state = self.native_state()
        self.width, self.height = state["w"], state["h"]

    def spec(self):
        return {
            "adapter_version": "1.0.0",
            "capabilities": Capabilities(images=True, action_mode="text").to_dict(),
            "action_schema": {"type": "string", "pattern": self.action_pattern(), "max_length": 32},
            "observation": "Public board fields and the native RGB board as image_png_base64.",
            "actions": self.actions,
            "goal": self.goal,
        }

    def native_state(self):
        return self.puzzle.get_puzzle_state()

    def observe(self):
        return {**self.public_board(self.native_state()), "native_status": self.puzzle.game_status(),
                "image_png_base64": png(self.frame())}

    def mouse(self, x, y, event, *, secondary=False):
        tile = self.midend.drawstate.contents.tilesize
        offset = 2 * (tile // 2)
        self.puzzle._process_key(self.puzzle.fe, x * tile + offset, y * tile + offset,
                                 event + (2 if secondary else 0))

    def click(self, x, y, *, secondary=False):
        self.mouse(x, y, constants.LEFT_BUTTON, secondary=secondary)
        self.mouse(x, y, constants.LEFT_RELEASE, secondary=secondary)

    def step(self, action):
        if self.puzzle.game_status():
            raise ValueError("episode closed")
        command, *coords = action.split()
        self.play(command, *map(int, coords))
        self.puzzle.proceed_animation()
        status = self.puzzle.game_status()
        return Transition(float(100 * status), terminated=status != 0)

    def success(self):
        return self.puzzle.game_status() == 1

    def metrics(self):
        status = self.puzzle.game_status()
        return {"success": int(status == 1), "native_status": status, "native_return": 100 * status}

    def fingerprint(self):
        return state_hash(self.native_state())

    def frame(self):
        return pygame.surfarray.array3d(self.puzzle.surf).transpose(1, 0, 2)

    def close(self):
        self.puzzle.destroy()


def coord_pattern(end):
    return "(?:" + "|".join(map(str, range(end))) + ")"
