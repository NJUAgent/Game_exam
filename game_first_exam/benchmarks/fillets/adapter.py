"""Expose native, fully settled Fish Fillets NG decisions."""
import json
from pathlib import Path

from contracts import Capabilities, Transition
from encoding import state_hash
from native import Native

ACTIONS = (*"udlrUDLR", "undo", "redo")


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        room = json.loads(Path(__file__).with_name("rooms.json").read_text())[self.family]
        self.weights = dict(zip("ABCDEFGH", room["weights"]))
        self.engine = Native(**room)
        self.tick = 0

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def observe(self):
        return dict(self.engine.state, weights=self.weights)

    def over(self):
        return self.success() or not self.engine.state["solvable"]

    def step(self, action):
        if self.over() or action not in ACTIONS:
            raise ValueError("Invalid or late fish movement")
        old = self.score()
        self.engine.step({"undo": "-", "redo": "+"}.get(action, action))
        self.tick += 1
        return Transition(self.score() - old, self.over())

    def score(self):
        return sum(self.engine.state[key][0] for key in ("small", "big")) / 2

    def metrics(self):
        return {"family": self.family, "tick": self.tick, "win": int(self.success()),
                "fraction_escaped": self.score(), "small": self.engine.state["small"][:2],
                "big": self.engine.state["big"][:2], "solvable": self.engine.state["solvable"]}

    def success(self):
        return bool(self.engine.state["solved"])

    def fingerprint(self):
        return state_hash([self.family, self.tick, self.observe()])

    def frame(self):
        from spectator import draw
        return draw(self.observe())

    def close(self):
        self.engine.close()
