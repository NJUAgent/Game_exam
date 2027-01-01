"""A sealed native OpenRA observation in, one list of orders out."""
import json
import time

PROFILE = "native-openenv"
MODES = ("text",)


def window(state):
    return 4, 1


def context(spec):
    return {"orders": spec["orders"]}


def fields(state, spec, memory):
    return {"observation": state["observation"], "callback_seconds": round(state["reply_timeout_s"], 2)}


class Live:
    def __init__(self, game, orders):
        self.game, self.orders = game, orders
        self.step_id = self.turn = self.match = 0

    def spec(self):
        return {"orders": self.orders}

    def observe(self):
        while True:
            value = self.game.request("/live")
            if value.get("done"):
                return {"step": self.step_id, "done": True}
            if value.get("turn", 0) > self.turn:
                self.turn = value["turn"]
                fresh = self.match != value["match"]
                self.match = value["match"]
                return dict(value, step=self.step_id, done=False, new_episode=fresh)
            time.sleep(0.15)

    def step(self, action, expected_step, request_id):
        if expected_step != self.step_id:
            raise ValueError("Stale OpenRA decision")
        try:
            commands = json.loads(action, parse_constant=lambda _: None)
            if not isinstance(commands, list):
                commands = None
            json.dumps(commands, allow_nan=False)
        except (ValueError, RecursionError):
            commands = None
        # A late reply must never be applied to the next match.
        packet = {"turn": self.turn, "commands": commands}
        try:
            receipt = self.game.request("/act", packet)
        except OSError:
            # Turn IDs are unique across the entire schedule. Retry only this turn.
            receipt = self.game.request("/act", packet)
        if type(receipt.get("accepted")) is not bool:
            raise ValueError("Missing OpenRA receipt")
        accepted = receipt["accepted"]
        if accepted:
            self.step_id += 1
        return dict(self.observe(), reply_accepted=accepted)


def client():
    from game_client import GameClient
    from openra_env.models import OpenRAAction
    return Live(GameClient(startup_timeout=180), OpenRAAction.model_json_schema())
