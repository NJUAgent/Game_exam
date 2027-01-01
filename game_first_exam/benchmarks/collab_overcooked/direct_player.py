"""A single seat. The other model has separate memory, files and a separate role socket."""
import json
import time

PROFILE = "native-role-dialogue"
MODES = ("text",)


def window(state):
    return 4, 1


def fields(state, spec, memory):
    return {"role": state["role"], "instructions": state["instructions"], "kitchen_steps": state["kitchen_steps"],
            "observation": state["observation"]}


def history_message(fields):
    return {"observation": fields["observation"]}


def validate(action):
    data = json.loads(action)
    if (not isinstance(data, dict) or not {"plan"} <= data.keys() <= {"plan", "message"}
            or any(not isinstance(x, str) or len(x) > 4096 or len(x.splitlines()) != 1 for x in data.values())):
        raise ValueError("Expected a single plan and optional message")


class Seat:
    def __init__(self, game):
        self.game = game

    def spec(self):
        return {}

    def observe(self):
        while True:
            state = self.game.observe()
            if state["done"]:
                return state
            if state["ready"]:
                spec = self.game.spec()
                return {**state, "role": spec["role"], "instructions": spec["instructions"]}
            time.sleep(0.1)

    def step(self, action, expected_step, request_id):
        reply = json.loads(action)
        self.game.step(reply["plan"], expected_step, message=reply.get("message", "[NOTHING]"))
        return self.observe()


def client():
    from game_client import GameClient
    return Seat(GameClient())
