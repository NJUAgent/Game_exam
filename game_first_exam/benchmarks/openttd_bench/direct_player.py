"""One allowlisted request to the same authenticated rail company per decision."""
import json
import os
import time

PROFILE = "native-company-api"
MODES = ("text",)


def window(state):
    return 7, 1


def fields(state, spec, memory):
    return {"reply": state["observation"]}


def context(spec):
    return {"commands": spec["commands"], "order_flags": spec["order_flags"]}


def validate(action):
    value = json.loads(action)
    if (not isinstance(value, dict) or value.keys() != {"cmd", "args"} or
            not isinstance(value["cmd"], str) or not isinstance(value["args"], dict) or len(action) > 3500):
        raise ValueError("Expected a single command")


class Company:
    def __init__(self, game, seconds):
        self.game = game
        self.deadline = time.monotonic() + seconds
        self.count = 0
        self.done = False
        self.commands = {
            c["name"]: c for c in game.schema["commands"]
            if not c.get("admin_only") and c["name"].startswith(("inspect.", "land.", "rail.", "vehicles.", "orders."))
        }
        self.reply = game.state()
        self.done = bool(self.reply.get("game_over"))

    def spec(self):
        return {"commands": {k: {"doc": c["doc"], "args": [
            [a["name"], a["type"], a["required"], a.get("choices")] for a in c["args"]]}
            for k, c in self.commands.items()}, "order_flags": self.game.order_flags}

    def observe(self):
        return {"step": self.count, "done": self.done, "time_left_s": max(0, self.deadline - time.monotonic()),
                "observation": self.reply}

    def submit(self, name, args):
        if name == "state" and not args:
            return self.game.state()
        if (name == "events" and args.keys() <= {"limit", "since"}
                and type(args.get("limit", 100)) is int and 1 <= args.get("limit", 100) <= 100
                and type(args.get("since", 0)) in (int, float) and args.get("since", 0) >= 0):
            return self.game.events(**args)
        if name == "wait" and args.keys() == {"months"} and type(args["months"]) is int and 0 < args["months"] <= 120:
            return self.game.wait(months=args["months"])
        if name == "finish" and not args:
            self.done = True
            return None
        if name not in self.commands or not args.keys() <= {a["name"] for a in self.commands[name]["args"]}:
            return {"error": "Unknown player command or arguments"}
        result = self.game.call(name, **args)
        # SDK Ticket contains a transport reference. Forward only its numeric id.
        if hasattr(result, "refresh") and hasattr(result, "id"):
            return {"ticket": result.id}
        return result

    def step(self, action, expected_step, request_id):
        from openttd_client.transport import OpenTTDError
        if self.done or expected_step != self.count:
            raise ValueError("Stale company decision")
        data = json.loads(action)
        try:
            self.reply = self.submit(data["cmd"], data["args"])
        except OpenTTDError as exc:
            if (exc.status is None and getattr(exc, "detail", None) is None
                    or exc.status is not None and (exc.status >= 500 or exc.status in (401, 403))):
                raise
            self.reply = {"error": "Company command rejected", "status": exc.status}
        if isinstance(self.reply, dict) and self.reply.get("game_over") is True:
            self.done = True
        self.count += 1
        return self.observe()


def client():
    from openttd_client import Game
    return Company(Game(), int(os.environ["OTTD_CONTROL_SECONDS"]))
