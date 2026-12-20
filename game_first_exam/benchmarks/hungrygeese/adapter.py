"""A coding agent plays a fixed season of 20 independent Hungry Geese matches."""
import random

from kaggle_environments.core import Environment
from kaggle_environments.envs.hungry_geese import hungry_geese as native

from bots import Controller, DIRECTIONS
from contracts import Capabilities, Transition
from encoding import state_hash
from instance_schema import LINEUPS, PRIMARY, SCHEDULE, TURNS
from metric_rules import outright
from spectator import render


class Adapter:
    def __init__(self, instance, assets=None):
        self.base_seed = instance["seed"]
        self.matches = []
        self._start()

    def _start(self):
        self.index = len(self.matches)
        self.seed = self.base_seed + self.index
        self.tier = SCHEDULE[self.index]
        random.seed(self.seed)
        self.env = Environment(specification=native.specification, configuration={"episodeSteps": TURNS + 1},
                               interpreter=native.interpreter, renderer=native.renderer,
                               html_renderer=native.html_renderer)
        self.env.reset(4)
        self.bots = [Controller(policy, self.env.configuration) for policy in LINEUPS[self.tier]]

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(DIRECTIONS)},
                "fields": native.specification["observation"], "players": 4,
                "matches": len(SCHEDULE), "turns": TURNS}

    def observe(self):
        return dict(self.env.state[0].observation, match=self.index + 1, tier=self.tier,
                    opponents=list(LINEUPS[self.tier]), completed=len(self.matches),
                    last_result=self.matches[-1] if self.matches else None)

    def step(self, action):
        obs = self.env.state[0].observation
        moves = [bot(obs, i) if self.env.state[i].status == "ACTIVE" else "NORTH"
                 for i, bot in enumerate(self.bots, 1)]
        self.env.step([action, *moves])
        status = [s.status for s in self.env.state]
        if any(s not in ("ACTIVE", "DONE") for s in status):
            raise ValueError("Invalid native player status")
        reward = 0.0
        if self.env.done or status[0] == "DONE":
            obs = self.env.state[0].observation
            scores = [p.reward for p in self.env.state]
            won = outright(scores, status)
            self.matches.append({"seed": self.seed, "tier": self.tier, "tick": obs["step"],
                                 "opponents": list(LINEUPS[self.tier]), "scores": scores,
                                 "status": status, "length": len(obs["geese"][0]),
                                 "won": won})
            reward = int(won) / len(SCHEDULE)
            if not self.finished():
                self._start()
        return Transition(reward, terminated=self.finished())

    def finished(self):
        return len(self.matches) == len(SCHEDULE)

    def wins(self):
        return sum(m["won"] for m in self.matches)

    def success(self):
        return self.wins() == len(SCHEDULE)

    def metrics(self):
        return {"win": int(self.success()), PRIMARY: self.wins() / len(SCHEDULE), "wins": self.wins(),
                "matches": list(self.matches), "current_tick": 0 if self.finished() else self.env.state[0].observation["step"]}

    def fingerprint(self):
        state = [(bot.tier, bot.last, bot.previous) for bot in self.bots]
        return state_hash([self.observe(), self.metrics(), random.getstate(), state])

    def frame(self):
        return render(self.observe(), self.wins(), [p.reward for p in self.env.state])

    def close(self):
        pass
