"""One pedal command per six 60 Hz ticks, with a finish line per course."""
import random

import pygame
from hill_racing_env.envs import hill_racing as native

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import GOALS

ACTIONS = ("coast", "gas", "reverse")


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.target = GOALS[self.family]
        self.game = native.HillRacingEnv()
        rng = random.getstate()
        try:
            self.obs, _ = self.game.reset(seed=instance["seed"])
        finally:
            random.setstate(rng)
        self.road = [(v.x, v.y) for v in self.game.ground.ground_vectors[:-2]]
        self.game.ground.scaled_ground_vectors = [v * native.SCALE for v in self.game.ground.ground_vectors]
        self.steps = 0
        self.ended = self.stuck = False
        self.history = state_hash([self.family, instance["seed"]])

    def spec(self):
        return {"adapter_version": "1.0.0",
                "capabilities": Capabilities(False, "enum", native_truncation=True).to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def success(self):
        return self.game.agent.score >= self.target and not self.game.agent.dead

    def observe(self):
        body = self.game.agent.car.chassis_body
        first = max(0, int(body.position.x * 2) - 2)
        return {**{k: v.tolist() for k, v in self.obs.items()},
                "pitch": -body.angle, "pitch_rate": -body.angularVelocity,
                "velocity": list(body.linearVelocity), "road": [list(p) for p in self.road[first:first+45]],
                "metres": self.game.agent.score, "target": self.target, "ticks": self.game.step_counter,
                "crashed": self.game.agent.dead}

    def step(self, action):
        if (type(action) is not str or action not in ACTIONS or self.steps >= self.limit
                or self.ended or self.stuck):
            raise ValueError("Invalid pedal or closed course")
        self.history = state_hash([self.history, action])
        self.steps += 1
        total = 0.0
        for _ in range(6):
            self.obs, reward, ended, self.stuck, _ = self.game.step(ACTIONS.index(action))
            total += float(reward)
            self.ended = ended or self.success()
            if self.ended or self.stuck:
                break
        # The exam finish may precede the native 1,000 m finish.
        return Transition(total, ended, self.stuck, policy_stop=self.success() and not ended and not self.stuck)

    def metrics(self):
        a = self.game.agent
        win = int(self.success())
        return {"win": win, "family": self.family, "metres": a.score, "target": self.target,
                "decisions": self.steps, "ticks": self.game.step_counter, "crashed": a.dead,
                "checkpoints": min(4 + win, 5 * a.score // self.target) / 5}

    def fingerprint(self):
        obs = self.observe()
        return state_hash([self.history, self.steps, obs, self.ended, self.stuck])

    def frame(self):
        view = pygame.Surface((native.SCREEN_WIDTH, native.SCREEN_HEIGHT))
        view.fill((135, 206, 235))
        previous = native.panX
        try:
            native.panX = self.game.agent.car.chassis_body.position.x * native.SCALE - 100
            self.game.ground.draw_ground(view)
            self.game.agent.draw_agent(view)
        finally:
            native.panX = previous
        return pygame.surfarray.array3d(pygame.transform.smoothscale(view, (640, 360))).transpose(1, 0, 2)

    def close(self):
        self.game.close()
