"""One native QWOP Gym session per trial. The public server enforces both limits."""
from importlib.metadata import version

import gymnasium as gym
import qwop_gym  # noqa: F401  # registers QWOP-v1

from config_schema import ADAPTER_VERSION, validate_instance
from contracts import Transition
from encoding import state_hash
from instance_schema import CAPABILITIES
from metric_rules import exam_metrics

ACTIONS = tuple(map(str, range(16)))


class Adapter:
    video_fps = 25
    video_stride = 2

    def __init__(self, instance, assets=None):
        validate_instance(instance)
        if version("qwop-gym") != instance["gym_version"]:
            raise ValueError("unexpected QWOP Gym version")
        self._family = instance["family"]
        self._env = gym.make(instance["env_id"], browser="/opt/game-exam/chromium-headless",
                             driver="/usr/bin/chromedriver", seed=instance["seed"], frames_per_step=6)
        try:
            self._obs, self._info = self._env.reset()
            if self._obs.shape != (60,) or self._env.action_space.n != 16:
                raise RuntimeError("unexpected native QWOP game interface")
        except BaseException:
            self.close()
            raise
        self._reward = 0.0
        self._distances = []
        self._done = False

    def spec(self):
        return {"adapter_version": ADAPTER_VERSION, "capabilities": dict(CAPABILITIES),
                "action_schema": {"type": "string", "enum": list(ACTIONS)},
                "keys": ["-", "Q", "W", "O", "P", "QW", "QO", "QP", "WO", "WP", "OP",
                         "QWO", "QWP", "QOP", "WOP", "QWOP"]}

    def _native_metrics(self):
        return {"time": float(self._info["time"]), "distance": float(self._info["distance"]),
                "is_success": int(self.success()), "native_return": self._reward}

    def observe(self):
        return {**self._native_metrics(), "body": self._obs.tolist()}

    def step(self, action):
        if self._done or action not in ACTIONS:
            raise ValueError("invalid QWOP action or finished episode")
        self._obs, reward, done, truncated, self._info = self._env.step(int(action))
        self._reward += float(reward)
        self._done = bool(done)
        self._distances.append(float(self._info["distance"]))
        return Transition(float(reward), terminated=self._done, truncated=bool(truncated))

    def success(self):
        return bool(self._info["is_success"])

    def metrics(self):
        # Only the final evidence carries the trace. Observations stay constant in size.
        score = exam_metrics(self._family, self._distances, self._done and not self.success())
        return {**self._native_metrics(), **score, "distances": self._distances.copy()}

    def fingerprint(self):
        observation = self.observe()
        observation.pop("time")  # Browser startup adds a variable offset to the native clock.
        return state_hash(observation)

    def encoded_frame(self):
        return bytes(self._env.unwrapped.render_bytes())

    def frame(self):
        return self._env.unwrapped.render_rgb()

    def close(self):
        worker = self._env.unwrapped.proc
        try:
            self._env.close()
        finally:
            # Gym can return before ChromeDriver has finished shutting down.
            worker.join(timeout=3)
            if worker.is_alive():
                worker.kill()
                worker.join(timeout=5)
            if worker.is_alive():
                raise RuntimeError("QWOP worker did not exit")
