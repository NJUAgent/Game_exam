"""One native Gymnasium LunarLander-v3 physics step per client request."""
from math import hypot

import gymnasium as gym

from contracts import Capabilities, Transition
from encoding import state_hash
from instance_schema import FLIGHTS, landing_score


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.flight = FLIGHTS[self.family]
        _, _, gravity, wind, turbulence, opening, *_ = self.flight
        self.env = gym.make("LunarLander-v3", gravity=gravity, enable_wind=bool(wind),
                            wind_power=wind, turbulence_power=turbulence, render_mode="rgb_array")
        self.state, _ = self.env.reset(seed=instance["seed"])
        # A fixed unscored prefix gives the agent a partly flown, potentially tilted lander.
        for command in opening:
            self.state, _, ended, limit, _ = self.env.step(int(command))
            if ended or limit or any(self.state[6:]):
                raise ValueError("Invalid airborne opening")
        self.total = self.last = 0.0
        self.main = self.side = 0
        self.speed = self.tilt = None
        self.done = False

    def spec(self):
        _, _, gravity, wind, turbulence, _, target, offset, speed, tilt, fuel = self.flight
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum", native_truncation=True).to_dict(),
                "action_schema": {"type": "string", "enum": ["0", "1", "2", "3"]},
                "wind": bool(wind), "gravity": gravity, "wind_power": wind, "turbulence_power": turbulence,
                "targets": {"min_return": target, "max_offset": offset, "max_speed": speed,
                            "max_tilt": tilt, "max_fuel": fuel}}

    def observe(self):
        return {"state": self.state.tolist(), "reward": self.last, "return": self.total,
                "fuel_used": 10 * self.main + self.side,
                "approach_speed": self.speed, "approach_tilt": self.tilt}

    def step(self, action):
        prior = self.state
        self.state, reward, ended, limit, _ = self.env.step(int(action))
        self.main += int(action == "2")
        self.side += int(action in ("1", "3"))
        if self.speed is None and any(self.state[6:]):
            # Snapshot before the collision impulse, not the resting velocity.
            self.speed = hypot(float(prior[2]), float(prior[3]))
            self.tilt = abs(float(prior[4]))
        self.last = float(reward)
        self.total += self.last
        self.done = bool(ended)
        return Transition(self.last, self.done, bool(limit))

    def success(self):
        return self.metrics()["win"] == 1

    def metrics(self):
        metrics = {"offset": float(self.state[0]), "approach_speed": self.speed, "approach_tilt": self.tilt,
                   "main_burns": self.main, "side_burns": self.side, "fuel_used": 10 * self.main + self.side,
                   "score": self.total, "last_reward": self.last}
        score = landing_score(self.family, self.done, metrics)
        return dict(metrics, landing_score=score, win=int(score == 1))

    def fingerprint(self):
        lander = self.env.unwrapped
        return state_hash([self.state.round(5), self.flight, lander.np_random.bit_generator.state,
                           self.env._elapsed_steps, self.total, self.main, self.side, self.speed, self.tilt])

    def frame(self):
        return self.env.render()

    def close(self):
        self.env.close()
