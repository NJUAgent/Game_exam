"""Transport Gym Sailing's native observations and rudder commands."""

import os
from importlib.metadata import version

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import gymnasium as gym
import gym_sailing  # noqa: F401 - registers the native environments
import numpy as np
import pygame

from contracts import Transition
from instance_schema import NATIVE_LIMIT, TARGET_RADIUS, VERSIONS, capabilities
from metric_rules import sailing_score
from server import digest


OBSERVATION_FIELDS = ("speed", "heading", "heading_rate", "bearing_to_target", "normalized_distance")
CONTINUOUS_RUDDER = r"[+-]?(?:0(?:\.[0-9]+)?|1(?:\.0+)?)"


class Adapter:
    def __init__(self, instance, assets=None):
        for package, expected in VERSIONS.items():
            if version(package) != expected:
                raise ValueError(f"expected {package} {expected}")
        self.instance = instance
        self.discrete = instance["env_id"] == "SailboatDiscrete-v0"
        self.env = gym.make(instance["env_id"], render_mode="rgb_array")

        # Native reset samples heading before its super().reset(seed=seed).
        seed = instance["seed"]
        gym.Env.reset(self.env.unwrapped, seed=seed)
        random_state = np.random.get_state()
        try:
            np.random.seed(seed)
            self.observation, _ = self.env.reset(seed=seed)
        finally:
            np.random.set_state(random_state)

        self.distance = float(np.linalg.norm(self.env.unwrapped.prev_distance2target))
        self.start_l8 = float(np.linalg.norm(self.env.unwrapped.prev_distance2target, 8))
        self.outcome = "sailing"
        self.steps = 0
        self.rendered_step = None
        self.last_frame = None

    def spec(self):
        action_schema = ({"enum": ["-1", "0", "1"]} if self.discrete
                         else {"pattern": CONTINUOUS_RUDDER, "max_length": 32})
        return {
            "action_schema": {"type": "string", **action_schema},
            "capabilities": capabilities(self.instance["env_id"]),
            "adapter_version": "1.0.0",
            "observation_fields": list(OBSERVATION_FIELDS),
            "native_step_limit": NATIVE_LIMIT,
        }

    def observe(self):
        return dict(zip(OBSERVATION_FIELDS, self.observation.tolist()))

    def step(self, action):
        native_action = int(action) + 1 if self.discrete else np.array([float(action)])
        self.observation, reward, terminated, truncated, info = self.env.step(native_action)
        self.steps += 1
        self.distance = float(info["distance2target"])
        if terminated:
            self.outcome = "target_reached" if self.distance < TARGET_RADIUS else "course_exit"
        elif truncated:
            self.outcome = "native_time_limit"
        return Transition(float(reward), bool(terminated), bool(truncated))

    def success(self):
        return self.outcome == "target_reached"

    def metrics(self):
        metrics = {"success": int(self.success()), "outcome": self.outcome, "distance_m": self.distance}
        metrics["sailing_score"] = sailing_score(self.instance["family"], self.distance)
        metrics["start_l8"] = self.start_l8
        metrics["final_l8"] = float(np.linalg.norm(self.env.unwrapped.prev_distance2target, 8))
        return metrics

    def fingerprint(self):
        boat = self.env.unwrapped.boat
        return digest({"step": self.steps, "position": [float(boat.x), float(boat.y)],
                       "heading": float(boat.heading), "heading_rate": float(boat.heading_dot),
                       "velocity": boat.velocity.tolist(), "outcome": self.outcome})

    def frame(self):
        if self.steps % 10 and self.outcome == "sailing" and self.steps != self.instance["max_steps"]:
            return None
        if self.rendered_step != self.steps:
            self.last_frame = self.env.render()
            self.rendered_step = self.steps
        return self.last_frame

    def close(self):
        # Upstream Renderer.close() invokes quit() when an SDL window exists.
        pygame.quit()
