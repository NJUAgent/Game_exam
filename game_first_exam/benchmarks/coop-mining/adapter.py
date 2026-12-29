"""Melting Pot's native Coop Mining scenario with one evaluated seat."""
import random

from contracts import Transition
from encoding import png, state_hash
from instance_schema import ACTIONS


class Adapter:
    def __init__(self, instance, assets=None):
        from absl import logging
        from meltingpot.python import scenario
        from meltingpot.python.configs.substrates import coop_mining

        logging.set_verbosity(logging.ERROR)
        config = scenario.get_config(instance["env_id"])
        if (config.substrate != "coop_mining" or config.is_focal != (True, False, False, False, False, False)
                or tuple(getattr(coop_mining, name) for name in ACTIONS) != coop_mining.ACTION_SET):
            raise ValueError("unexpected native Coop Mining scenario")
        self.instance = instance
        self.target = instance["target"]
        self.ticks = 0
        self.total = 0.0
        self.extracted = [0, 0]
        self.background = []
        random.seed(instance["seed"])
        self.env = scenario.build(instance["env_id"])
        observables = self.env.observables()
        observables.background.names.subscribe(self.background.extend)
        observables.substrate.timestep.subscribe(self.capture_world)
        observables.substrate.events.subscribe(self.on_event)
        self.timestep = self.env.reset()
        self.capture_observation()
        if len(self.background) != 5 or self.env.action_spec()[0].num_values != len(ACTIONS):
            self.close()
            raise ValueError("unexpected native Coop Mining population or action spec")

    def capture_world(self, timestep):
        self.world = timestep.observation[0]["WORLD.RGB"]

    def on_event(self, event):
        name, fields = event
        if name == "extraction":
            data = dict(zip(fields[1::2], fields[2::2]))
            if int(data[b"player"]) == 1:
                self.extracted[int(data[b"ore_type"]) - 1] += 1

    def capture_observation(self):
        obs, = self.timestep.observation
        self.rgb = obs["RGB"]
        self.ready = float(obs["READY_TO_SHOOT"])
        if (set(obs) != {"RGB", "READY_TO_SHOOT"} or self.rgb.shape != (88, 88, 3)
                or str(self.rgb.dtype) != "uint8" or not 0 <= self.ready <= 1):
            raise ValueError("unexpected native Coop Mining observation")

    def spec(self):
        return {"adapter_version": self.instance["adapter_version"], "capabilities": self.instance["capabilities"],
                "action_schema": {"type": "string", "enum": list(ACTIONS)}, "target": self.target}

    def observe(self):
        return {"image_png_base64": png(self.rgb), "ready_to_mine": self.ready,
                "reward": float(self.timestep.reward[0]), "native_return": self.total}

    def step(self, action):
        self.timestep = self.env.step([ACTIONS.index(action)])
        self.ticks += 1
        reward = float(self.timestep.reward[0])
        self.total += reward
        self.capture_observation()
        last = self.timestep.last()
        terminal = last and self.timestep.discount == 0
        return Transition(reward, bool(terminal), bool(last and not terminal))

    def metrics(self):
        iron, gold = self.extracted
        fraction = min(1.0, self.total / self.target)
        return {"native_return": self.total, "iron": iron, "gold": gold,
                "target_fraction": fraction, "normalized_score": 100 * fraction}

    def success(self):
        return self.total >= self.target

    def fingerprint(self):
        return state_hash([self.ticks, self.background, self.world.tobytes(), self.rgb.tobytes(),
                           self.ready, self.total, self.extracted, self.timestep.step_type.name])

    def frame(self):
        return self.world

    def close(self):
        self.env.close()
