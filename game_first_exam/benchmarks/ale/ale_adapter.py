"""Native ALE v5 bindings shared by the individual Atari benchmarks."""
import importlib.metadata

import gymnasium
from contracts import Capabilities, Transition
from encoding import png, state_hash


class ArcadeAdapter:
    def __init__(self, instance, assets=None):
        for name, version in instance["engine_versions"].items():
            if importlib.metadata.version(name) != version:
                raise ValueError(f"version mismatch: {name}")
        self.env = gymnasium.make(
            "ale_py:" + self.ENV_ID, mode=instance["mode"], difficulty=instance["difficulty"],
            obs_type="rgb", frameskip=4, repeat_action_probability=0.25,
            full_action_space=False, max_num_frames_per_episode=108_000,
        )
        self.image, self.info = self.env.reset(seed=instance["seed"])
        self.actions = self.env.unwrapped.get_action_meanings()
        for count, action in instance["opening"]:
            for _ in range(count):
                self.image, _, terminated, truncated, self.info = self.env.step(self.actions.index(action))
                if terminated or truncated:
                    self.env.close()
                    raise ValueError("frozen ALE opening ended before play")
        self.target = instance["target"]
        self.total_return = self.reward = 0.0

    def spec(self):
        height, width = self.image.shape[:2]
        return {
            "adapter_version": "1.0.0",
            "capabilities": Capabilities(images=True, action_mode="enum", native_truncation=True).to_dict(),
            "action_schema": {"type": "string", "enum": self.actions},
            "observation": {"width": width, "height": height, "encoding": "image_png_base64"},
            "frameskip": 4,
            "target": self.target,
        }

    def observe(self):
        return {"image_png_base64": png(self.image), "lives": int(self.info["lives"]),
                "reward": self.reward, "native_return": self.total_return}

    def step(self, action):
        self.image, reward, terminated, truncated, self.info = self.env.step(self.actions.index(action))
        self.reward = float(reward)
        self.total_return += self.reward
        return Transition(self.reward, terminated, truncated)

    def success(self):
        return self.eligible() and self.total_return >= self.target

    def eligible(self):
        return True

    def metrics(self):
        fraction = min(1.0, max(0.0, self.total_return / self.target)) if self.eligible() else 0.0
        return {"native_return": self.total_return, "lives": int(self.info["lives"]),
                "target_fraction": fraction, "normalized_score": 100 * fraction}

    def fingerprint(self):
        return state_hash(self.env.unwrapped.ale.cloneSystemState().serialize())

    def frame(self):
        return self.image

    def close(self):
        self.env.close()
