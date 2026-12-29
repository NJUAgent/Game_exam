"""Common protocol for synchronous, two-seat GameBench matches."""
import random

from contracts import Capabilities, Transition
from encoding import state_hash


class MatchAdapter:
    def __init__(self, instance, assets=None):
        self.seat = instance["seat"]
        self.depth = instance["opponent_depth"]
        self.rng = random.Random(instance["seed"])
        self.returns = None
        self.options = {}
        self.setup()
        self.advance()

    def advance(self):
        while (returns := self.result()) is None:
            self.options = self.legal()
            if self.turn() == self.seat:
                return
            self.apply(self.choose(self.depth, self.rng))
        self.returns, self.options = returns, {}

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": r"[\x20-\x7e]{1,96}", "max_length": 96}}

    def observe(self):
        outcome = None
        if self.returns is not None:
            outcome = "win" if self.success() else "draw" if self.returns[0] == self.returns[1] else "loss"
        return {**self.public_board(), "seat": self.seat, "outcome": outcome,
                "legal_actions": [{"id": action, "label": label} for action, label in self.options.items()]}

    def step(self, action):
        if action not in self.options:
            raise ValueError("action is not legal in the current position")
        self.apply(action)
        self.advance()
        return Transition(0 if self.returns is None else self.returns[self.seat], self.returns is not None)

    def success(self):
        return self.returns is not None and self.returns[self.seat] == 1

    def metrics(self):
        win = int(self.success())
        return {"win": win, "native_returns": self.returns, "normalized_score": 100 * win}

    def fingerprint(self):
        return state_hash([self.depth, self.observe(), self.returns, self.rng.getstate()])

    def close(self):
        pass
