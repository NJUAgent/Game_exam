"""Wrap a native two-player OpenSpiel state and step up to the next agent decision."""
import random

import numpy as np
import pyspiel
from PIL import Image, ImageDraw, ImageFont

from contracts import Capabilities, Transition
from encoding import state_hash
from opponent import make_opponent


class Adapter:
    def __init__(self, instance, assets=None):
        self.game = pyspiel.load_game(instance["env_id"], instance["game_parameters"])
        self.state = self.game.new_initial_state()
        self.seat = instance["seat"]
        self.seed = instance["seed"]
        self.opponent = make_opponent(instance["env_id"], instance["game_parameters"],
                                      instance["opponent_strength"])
        self.dice = random.Random(self.seed)
        self.advance()

    def advance(self):
        while not self.state.is_terminal() and self.state.current_player() != self.seat:
            if self.state.is_chance_node():
                actions, weights = zip(*self.state.chance_outcomes())
                action = self.dice.choices(actions, weights)[0]
            else:
                action = self.opponent(self.state)
            self.state.apply_action(action)

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": "0|[1-9][0-9]{0,5}", "max_length": 6}}

    def observe(self):
        terminal = self.state.is_terminal()
        return {"seat": self.seat, "board": self.state.observation_string(self.seat),
                "legal_actions": [
                    {"id": str(action), "label": self.state.action_to_string(self.seat, action)}
                    for action in self.state.legal_actions(self.seat)
                ] if not terminal else [],
                "outcome": ("loss", "draw", "win")[int(self.state.player_return(self.seat)) + 1] if terminal else None}

    def step(self, action):
        move = int(action)
        if self.state.is_terminal() or move not in self.state.legal_actions(self.seat):
            raise ValueError("action is not legal in the current position")
        before = self.state.player_return(self.seat)
        self.state.apply_action(move)
        self.advance()
        return Transition(self.state.player_return(self.seat) - before, self.state.is_terminal())

    def metrics(self):
        win = int(self.success())
        return {"normalized_score": 100 * win, "win": win, "native_returns": self.state.returns()}

    def success(self):
        return self.state.is_terminal() and self.state.player_return(self.seat) > 0

    def fingerprint(self):
        return state_hash([str(self.game), self.state.serialize(), self.dice.getstate()])

    def frame(self):
        image = Image.new("RGB", (640, 448), "#192229")
        draw = ImageDraw.Draw(image)
        font = ImageFont.truetype("DejaVuSansMono.ttf", 16)
        draw.text((20, 16), f"{self.game.get_type().long_name}  |  Seat {self.seat}  |  Native ply {self.state.move_number()}",
                  fill="#a3d5f2", font=font)
        draw.multiline_text((20, 53), str(self.state), fill="white", font=font, spacing=2)
        return np.asarray(image)

    def close(self):
        pass
