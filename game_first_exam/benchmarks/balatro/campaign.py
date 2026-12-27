"""Continuous fixed-stake runs with public shop and hand observations."""
from balatro_bot.engine.client import EngineClient
from balatro_bot.game.client import RPCError
from contracts import Capabilities, Transition
from encoding import state_hash
from spectator import draw

from instance_schema import RUNS, progress_score

COMMANDS = {
    "SELECTING_HAND": ("play", "discard", "sell", "use"),
    "SHOP": ("buy", "sell", "reroll", "use", "next_round"),
    "SMODS_BOOSTER_OPENED": ("pack",),
    "BLIND_SELECT": ("select",),
    "ROUND_EVAL": ("cash_out",),
}


def parameters(verb, args):
    if verb in ("play", "discard"):
        ids = list(map(int, args))
        if not 1 <= len(ids) <= 5 or len(ids) != len(set(ids)):
            raise ValueError
        return {"cards": ids}
    if verb in ("buy", "sell"):
        kinds = ("card", "voucher", "pack") if verb == "buy" else ("joker", "consumable")
        if len(args) != 2 or args[0] not in kinds:
            raise ValueError
        return {args[0]: int(args[1])}
    if verb == "pack" and args == ["skip"]:
        return {"skip": True}
    if verb in ("pack", "use"):
        if not args or len(args) > 6:
            raise ValueError
        result = {"card" if verb == "pack" else "consumable": int(args[0])}
        if len(args) > 1:
            result["cards"] = list(map(int, args[1:]))
        return result
    if args:
        raise ValueError
    return {}


class Campaign:
    def __init__(self, instance, assets=None):
        seed, self.deck, self.stake = RUNS[instance["family"]]
        self.goal = 24
        self.plays = 0
        self.engine = EngineClient()
        self.engine.menu()
        self.engine.start(self.deck, self.stake, f"GAMEXAM{seed}")
        self.state = self.engine.call("select")
        self.cleared = []
        self.targets = []
        self.error = ""

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": r"[a-z_]+(?: (?:[a-z]+|[0-9]{1,2})){0,6}"},
                "blinds": self.goal}

    def target(self):
        return next((b["score"] for b in self.state["blinds"].values() if b["status"] == "CURRENT"), 0)

    def observe(self):
        s = self.state
        visible = {k: s[k] for k in ("state", "round", "money", "jokers", "hands", "blinds",
                   "ante_num", "round_num", "consumables", "shop", "packs", "pack", "vouchers") if k in s}
        hand = s.get("hand", {}).get("cards", [])
        visible["hand"] = [({"hidden": True} if "face_down" in str(c.get("state", "")).lower()
                            or "facedown" in str(c.get("state", "")).lower() else c) for c in hand]
        visible.update(cleared=self.cleared.copy(), target=self.target(), goal=self.goal,
                       actions=list(COMMANDS.get(s["state"], ())), error=self.error)
        visible.update(deck=self.deck, stake=self.stake, plays=self.plays)
        return visible

    def step(self, action):
        verb, *args = action.split()
        phase = self.state["state"]
        self.error = ""
        try:
            if verb not in COMMANDS.get(phase, ()):
                raise ValueError
            params = parameters(verb, args)
        except ValueError:
            self.error = "Invalid arguments or phase"
            return Transition(0)
        target = self.target()
        try:
            state = self.engine.call(verb, params)
        except RPCError as error:
            if error.name == "INTERNAL_ERROR":
                raise
            self.error = error.name
            return Transition(0)
        if verb == "play":
            self.plays += 1
        self.state = state
        advanced = state["state"] == "ROUND_EVAL" and phase == "SELECTING_HAND"
        if advanced:
            self.cleared.append(state["round"]["chips"])
            self.targets.append(target)
        done = len(self.cleared) == self.goal or state["state"] == "GAME_OVER"
        count = len(self.cleared)
        reward = progress_score(count) - progress_score(count - 1) if advanced else 0
        return Transition(reward, done)

    def success(self):
        return len(self.cleared) == self.goal and self.state["won"]

    def metrics(self):
        return {"progress": progress_score(len(self.cleared)), "deck": self.deck,
                "win": int(self.success()), "scores": self.cleared, "targets": self.targets,
                "phase": self.state["state"], "native_win": self.state["won"],
                "blinds_cleared": len(self.cleared), "ante": self.state["ante_num"],
                "plays": self.plays, "cash": self.state["money"], "stake": self.state["stake"]}

    def fingerprint(self):
        return state_hash([self.observe(), self.goal])

    def frame(self):
        obs = self.observe()
        obs["cards"] = [c.get("key", "?_?") for c in obs["hand"]]
        return draw(obs)

    def close(self):
        self.engine.close()
        self.engine._proc.stdin.close()
        self.engine._proc.stdout.close()
