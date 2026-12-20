"""WitnessBench rule-discovery puzzles behind the Game Exam adapter contract."""
import json
from pathlib import Path
import textwrap

import numpy as np
from instance_schema import PLANNING
from contracts import Capabilities, Transition
from encoding import state_hash
from PIL import Image, ImageDraw
from witness_agent.actions import ActionSemantics, MoveSemantics
from witness_agent.board import board_block
from witness_agent.view import board_view, state_key
from witness_env import make_game
from witness_env.client import LocalGameClient

ACTIONS = ("ACTION1", "ACTION2", "ACTION3", "ACTION4", "ACTION5", "RESET")
_IDS = {"RESET": 0, "ACTION1": 1, "ACTION2": 2, "ACTION3": 3, "ACTION4": 4, "ACTION5": 5}
LEVEL_BUDGET = 300


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        self.games = instance["game_id"].split("-")
        self.plans = None
        if instance["game_id"] in PLANNING:
            self.plans = json.loads(Path(__file__).with_name("boards.json").read_text())[instance["game_id"]]
            if len(self.plans) != len(self.games) or any(len(levels) != 5 for levels in self.plans):
                raise ValueError("incomplete WitnessBench planning sequence")
            self.plans_hash = state_hash(self.plans)
        self.independent = instance["max_steps"] == 3000
        self.results = []
        self.steps = 0
        self._start_game(0)

    def _start_game(self, index, offset=0):
        self.index = index
        self.offset = offset
        if self.plans is None and not offset:
            self.game = make_game(self.games[index])
        else:
            # The environment owns all transitions, checks and rendering.
            # Only its board provider differs from the public validation set.
            from witness_env.base import load_level_configs
            source = self.plans[index] if self.plans else load_level_configs(self.games[index])
            levels = source[offset:]

            class Planned(type(make_game(self.games[index]))):
                def _level_configs(self):
                    return levels

            self.game = Planned()
        self.client = LocalGameClient(self.game)
        self.env = self.client
        self.state = self.client.reset()
        self.view = board_view(self.state.truth)
        self.key = state_key(self.view)
        self.level_steps = 0
        self.acts = 0
        self.confirms = 0
        self.uses = {i: 0 for i in (1, 2, 3, 4)}
        self.noops = {i: 0 for i in (1, 2, 3, 4)}

    def spec(self):
        return {"adapter_version": "1.0.0",
                "capabilities": Capabilities(images=False, action_mode="enum", native_truncation=True).to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS) + (["SKIP"] if self.independent else []), "max_length": 8},
                "observation": ("the current board as text with all its clues, rules given in the task"
                                if self.plans else
                                "the board as text, rendered the way the WitnessBench harness shows it; the level rules stay hidden"),
                "actions": "ACTION1-ACTION4 move the path tip, ACTION5 checks the level rule, RESET restarts the current level (completed levels are kept)"
                           + (", SKIP forfeits the current board" if self.independent else "")}

    @property
    def completed(self):
        if self.independent:
            return sum(self.results)
        return self.index * self.state.win_levels + self.state.levels_completed

    @property
    def target(self):
        return len(self.games) * 5

    def observe(self):
        return {"board": self._board(), "progress": f"{self.completed}/{self.target} levels",
                "won": self.success()}

    def step(self, action):
        if self.independent and action == "SKIP":
            self.steps += 1
            return self._forfeit()
        previous = self.state.levels_completed
        pre = self.key
        # The engine full-resets when RESET is the first action after a level change; the harness
        # never sends such a RESET. Keep completed levels: count it without touching the engine.
        if action == "RESET" and self.acts == 0:
            self.steps += 1
            self.level_steps += 1
            if self.independent and self.level_steps >= LEVEL_BUDGET:
                return self._forfeit()
            return Transition(0.0, bool(self.state.won), self.level_steps >= LEVEL_BUDGET)
        self.state = self.client.step(_IDS[action])
        self.steps += 1
        self.view = board_view(self.state.truth)
        self.key = state_key(self.view)
        if self.state.levels_completed != previous:
            self.level_steps, self.confirms, self.acts = 0, 0, 0
            self.uses = {i: 0 for i in self.uses}
            self.noops = {i: 0 for i in self.noops}
        else:
            self.level_steps += 1
            if action == "RESET":
                self.acts = 0
            else:
                self.acts += 1
                if action == "ACTION5":
                    self.confirms += 1
                else:
                    aid = _IDS[action]
                    self.uses[aid] += 1
                    if self.key == pre:
                        self.noops[aid] += 1
        reward = float(max(0, self.state.levels_completed - previous))
        if self.independent:
            if reward:
                self.results.append(1)
            elif self.level_steps >= LEVEL_BUDGET:
                return self._forfeit()
        if self.state.won and self.index + 1 < len(self.games):
            self._start_game(self.index + 1)
        terminated = bool(self.state.won)
        return Transition(reward, terminated,
                         not terminated and self.level_steps >= LEVEL_BUDGET)

    def _forfeit(self):
        # Start a fresh native environment on the remaining layouts only.
        # Neither an answer nor a synthetic confirmation is used to advance.
        self.results.append(0)
        ended = len(self.results) == self.target
        if not ended:
            self._start_game(*divmod(len(self.results), 5))
        return Transition(0.0, ended, False)

    def success(self):
        return self.completed == self.target if self.independent else bool(self.state.won)

    def metrics(self):
        report = {"levels_completed": self.completed, "win_levels": self.target,
                  "won": int(self.success()), "steps": self.steps}
        if self.independent:
            report.update(map_results=list(self.results) + [0] * (self.target - len(self.results)),
                          map_score=self.completed / self.target)
        else:
            report.update(map_results=[1] * self.completed + [0] * (self.target - self.completed),
                          map_score=self.completed / self.target)
        return report

    def fingerprint(self):
        value = {"state": self.key, "level": self.completed}
        if self.plans is not None:
            value["plans"] = self.plans_hash
        if self.independent and 0 in self.results:
            value["outcomes"] = list(self.results)
        return state_hash(value)

    def frame(self):
        board = self._board()
        size = (720, 720)
        if self.plans is not None:
            # Keep long paths and all clues inside the recording.
            size = (960, 1536)
            board = "\n".join(part for line in board.splitlines()
                              for part in (textwrap.wrap(line, 126) if len(line) > 126 else [line]))
        canvas = Image.new("RGB", size, (245, 246, 248))
        draw = ImageDraw.Draw(canvas)
        draw.multiline_text((16, 16), board, fill=(30, 30, 30), spacing=4)
        return np.asarray(canvas)

    def close(self):
        pass

    def _semantics(self):
        moves = []
        for i in (1, 2, 3, 4):
            times = self.uses[i]
            moves.append(MoveSemantics(action=i, status="observed" if times else "untested", direction=None,
                                       times=times, noop_rate=self.noops[i] / times if times else None,
                                       inverse=None))
        return ActionSemantics(moves=tuple(moves), confirm_presses=self.confirms)

    def _board(self):
        heading = ""
        if len(self.games) > 1:
            heading = (f"Set {self.index+1}/{len(self.games)} ({self.games[self.index]})"
                       f" | {self.completed}/{self.target} cleared"
                       f" | {self.instance['max_steps']-self.steps} actions remaining overall\n")
        return heading + board_block(self.view, level=self.offset + self.state.levels_completed, level_total=5,
                           semantics=self._semantics(), movement="",
                           budget=f"Budget: actions on this level {self.level_steps} of {LEVEL_BUDGET}")
