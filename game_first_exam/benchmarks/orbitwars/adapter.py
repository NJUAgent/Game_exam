"""Kaggle's interpreter resolves simultaneous turns. Only seat zero is public."""
import json
import random
from math import hypot
from metric_rules import CAMPAIGNS, SERIES, Campaign, mission_complete, won
from opponents import moves

from kaggle_environments.core import Environment
from kaggle_environments.envs.orbit_wars import orbit_wars as native

from contracts import Capabilities, Transition
from encoding import state_hash
from spectator import render


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.campaign = Campaign(self.family) if self.family in CAMPAIGNS else None
        self.series = SERIES.get(self.family)
        self.results = []
        self.tick = 0
        if self.series:
            self.count = len(self.series["stock"])
            self.open_match(instance["seed"], self.series["turns"])
        else:
            self.count = 2 if self.family == "duel" else 4
            self.open_match(instance["seed"], instance["max_steps"])

    def open_match(self, seed, turns):
        random.seed(seed)
        config = {"episodeSteps": turns + 1, "seed": seed}
        self.env = Environment(specification=native.specification, configuration=config,
                               interpreter=native.interpreter, renderer=native.renderer,
                               html_renderer=native.html_renderer)
        self.env.reset(self.count)
        self.targets = [{} for _ in range(self.count)]
        if self.series:
            for seat in self.env.state:
                for planet in seat.observation.planets:
                    if planet[1] >= 0:
                        planet[5] = self.series["stock"][planet[1]]

    def spec(self):
        public = {"campaign": self.campaign.windows} if self.campaign else {}
        if self.series:
            public["series"] = self.series
        return {**public, "adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "max_length": 4096, "pattern": r"(?s)\s*\[.*\]\s*"},
                "fields": native.specification["observation"], "players": self.count}

    def observe(self):
        observation = dict(self.env.state[0].observation)
        if self.campaign:
            observation["campaign_progress"] = self.campaign.progress()
        if self.series:
            observation["match_number"] = min(len(self.results) + 1, len(self.series["seeds"]))
            observation["completed_matches"] = list(self.results)
        return observation

    def opponent(self, seat):
        if self.series:
            visible = self.env.state[0].observation
            fields = ("step", "angular_velocity", "comet_planet_ids", "planets", "fleets")
            board = {key: visible[key] for key in fields}
            return moves(board, seat, self.series["opponents"][seat - 1],
                         self.targets[seat], self.series["turns"])
        return native.starter_agent(dict(self.observe(), player=seat))

    def step(self, action):
        states = self.env.state
        orders = [parse(action)]
        for i in range(1, self.count):
            orders.append(self.opponent(i) if states[i].status == "ACTIVE" else [])
        self.env.step(orders)
        self.tick += 1
        if self.series:
            return self.advance_series()
        if self.campaign:
            self.audit_campaign()
        return Transition(float(self.success()), terminated=self.finished())

    def advance_series(self):
        if not self.env.done:
            return Transition(0.0, terminated=False)
        obs = self.observe()
        ships = [0] * self.count
        for planet in obs["planets"]:
            if planet[1] >= 0:
                ships[planet[1]] += planet[5]
        for fleet in obs["fleets"]:
            ships[fleet[1]] += fleet[6]
        seeds = self.series["seeds"]
        scores = self.scores()
        self.results.append({"seed": seeds[len(self.results)], "turns": obs["step"],
                             "scores": scores, "ships": ships})
        complete = len(self.results) == len(seeds)
        if not complete:
            self.open_match(seeds[len(self.results)], self.series["turns"])
        return Transition(float(won(scores)), terminated=complete)

    def series_score(self):
        return sum(won(game["scores"]) for game in self.results) / len(self.series["seeds"])

    def finished(self):
        if self.series:
            return len(self.results) == len(self.series["seeds"])
        return self.env.done or self.env.state[0].status != "ACTIVE"

    def scores(self):
        return [s.reward for s in self.env.state]

    def audit_campaign(self):
        obs = self.observe()
        worlds = [p for p in obs["planets"] if p[1] == 0 and p[0] not in obs["comet_planet_ids"]]
        rotating = [p for p in worlds if hypot(p[2]-50, p[3]-50) + p[4] < 50]
        sectors = [0, 0, 0, 0]
        for p in worlds:
            sectors[int(p[2] >= 50) + 2 * int(p[3] >= 50)] += 1
        current = self.holdings()
        values = {"hold": [p[0] for p in worlds], "quadrant": min(sectors),
                  "territory": len(worlds), "reserve": sum(p[5] for p in rotating),
                  "production": current["orbital_production"], "ships": current["ships"]}
        self.campaign.update(obs["step"], values, self.finished())

    def holdings(self):
        if self.family in ("duel", "arena"):
            return {}
        obs = self.observe()
        owned = [p for p in obs["planets"] if p[1] == 0]
        regular = [p for p in owned if p[0] not in obs["comet_planet_ids"]]
        production = sum(p[6] for p in regular if hypot(p[2]-50, p[3]-50) + p[4] < 50)
        ships = sum(p[5] for p in owned) + sum(f[6] for f in obs["fleets"] if f[1] == 0)
        proof = {"campaign_progress": self.campaign.progress()} if self.campaign else {}
        return {**proof, "territory": len(regular), "orbital_production": production, "ships": ships}

    def success(self):
        if self.series:
            return self.series_score() == 1
        scores = self.scores()
        return self.env.done and scores[0] > max(scores[1:]) and mission_complete(self.family, self.holdings())

    def metrics(self):
        if self.series:
            return {"win": self.series_score(), "tick": self.tick, "completed_matches": list(self.results),
                    "scores": self.scores(), "status": [s.status for s in self.env.state],
                    "match_turn": self.observe()["step"]}
        return {**self.holdings(), "win": int(self.success()), "scores": self.scores(),
                "status": [s.status for s in self.env.state], "tick": self.observe()["step"]}

    def fingerprint(self):
        board = self.observe()
        # At reset some native positions differ by one ulp between platform
        # math libraries. Quantize only the hash input for opted-in series.
        if self.tick == 0 and self.series and "fingerprint_digits" in self.series:
            digits = self.series["fingerprint_digits"]
            for key in ("planets", "initial_planets"):
                board[key] = [p[:2] + [round(p[2], digits), round(p[3], digits)] + p[4:]
                              for p in board[key]]
        parts = [board, self.metrics(), random.getstate()]
        if self.campaign:
            parts.append(self.campaign.windows)
        if self.series:
            parts.append(self.series)
        return state_hash(parts)

    def frame(self):
        return render(self.observe(), self.metrics(), self.finished())

    def close(self):
        pass


def parse(action):
    try:
        orders = json.loads(action)
    except (ValueError, RecursionError):
        return []
    return [m for m in orders if isinstance(m, list) and len(m) == 3
            and type(m[0]) is int and type(m[2]) is int and 0 < m[2] < 2**31
            and type(m[1]) in (float, int) and -1e6 < m[1] < 1e6]
