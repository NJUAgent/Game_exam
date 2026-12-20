"""Single PWEnv slot. Capture its last state before VecEnv starts another game."""
from contextlib import contextmanager
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
import re
from threading import Lock
from types import SimpleNamespace

import numpy as np
import torch
import powderworld
from powderworld import default_envs
from powderworld.env import PWEnv

from config_schema import ADAPTER_VERSION, validate_instance
from contracts import Transition
from encoding import state_hash
from instance_schema import CAPABILITIES, ENGINE_VERSIONS, GOALS, HORIZON, match_limit, success

_ACTION = re.compile(r"(?:[0-9]|1[0-9]|20)(?: [0-7]){4}")
_RNG_LOCK = Lock()
_SOURCE = ("__init__.py", "base_vec_env.py", "default_envs.py", "env.py", "gen.py", "rews.py", "sim.py")
_SOURCE_HASH = "91bca44134e19f4c0486eaabd2285b022ae151adc6b1d1b4d6e6ba54468ed607"


def check_engine():
    root = Path(powderworld.__file__).parent
    digest = sha256()
    for name in _SOURCE:
        digest.update((root / name).read_bytes().replace(b"\r\n", b"\n"))
    if digest.hexdigest() != _SOURCE_HASH:
        raise ValueError("unexpected Powderworld engine sources")
    for package, expected in ENGINE_VERSIONS.items():
        actual = powderworld.__version__ if package == "powderworld" else version(package)
        if actual != expected and not (package == "torch" and actual == expected + "+cpu"):
            raise ValueError(f"unexpected {package} version")
    # Only the upstream env module uses the removed np.bool alias.
    if powderworld.env.np is np:
        powderworld.env.np = SimpleNamespace(**vars(np), bool=np.bool_)


class _SingleEpisode(PWEnv):
    terminal_world = None

    def get_rew_batch(self):
        reward = super().get_rew_batch()
        if self.tasks[0].num_actions_taken == HORIZON:
            # step_wait replaces the task and overwrites both tensors after this call.
            self.terminal_world = self.world.clone()
            self.terminal_goal = self.reward_matrices.clone()
            self.terminal_task = self.tasks[0]
        return reward


class Adapter:
    def __init__(self, instance, assets=None):
        validate_instance(instance)
        check_engine()
        self._goal = GOALS[instance["family"]]
        self._calibration = instance["calibration"]
        self._seed = instance["seed"]
        self._numpy = np.random.RandomState(self._seed).get_state()
        self._torch = torch.Generator().manual_seed(self._seed).get_state()
        with self._rng():
            generate = getattr(default_envs, self._goal.generator)
            self._env = _SingleEpisode(generate(), num_envs=1, device="cpu", use_jit=False)
            self._obs = self._env.reset()[0]
        if not np.isin(self._obs[2], [0, 1]).all() or self._obs[2].sum() != self._goal.area:
            raise ValueError("unexpected native target weights")
        if instance["family"] == "build-kangaroo-bridge":
            kangaroo = self._env.pw.element_names.index("agentKangaroo")
            if np.count_nonzero(self._obs[0] == kangaroo) != match_limit(instance):
                raise ValueError("bridge population differs from the frozen map")
        self._disabled = tuple(self._env.tasks[0].config["agent"]["disabled_elements"])
        self._closed = self._done = False
        self._return = 0.0
        self._cells = []
        self._nulls = []

    @contextmanager
    def _rng(self):
        with _RNG_LOCK, torch.random.fork_rng(devices=[]), torch.no_grad():
            previous = np.random.get_state()
            try:
                np.random.set_state(self._numpy)
                torch.set_rng_state(self._torch)
                yield
            finally:
                self._numpy = np.random.get_state()
                self._torch = torch.get_rng_state()
                np.random.set_state(previous)

    def spec(self):
        return {
            "adapter_version": ADAPTER_VERSION, "capabilities": dict(CAPABILITIES),
            "action_schema": {"type": "string", "pattern": _ACTION.pattern, "max_length": 10},
            "actions": "element block_x block_y dx dy. Position = (8*block_x+dx, 8*block_y+dy). "
                       "Element 0 and disabled element IDs wait. Two ticks per action.",
            "disabled_elements": list(self._disabled),
            "elements": list(self._env.pw.element_names),
            "observation": "Native 64x64 element, target and weight grids, progress and done planes as scalars.",
        }

    def observe(self):
        return {"elements": self._obs[0].astype(int).tolist(), "target": self._obs[1].astype(int).tolist(),
                "weight": self._obs[2].astype(int).tolist(), "progress": float(self._obs[3, 0, 0]),
                "done": bool(self._obs[4, 0, 0])}

    def step(self, action):
        if self._closed or self._done:
            raise ValueError("Powderworld episode closed")
        if not isinstance(action, str) or not _ACTION.fullmatch(action):
            raise ValueError("expected a native MultiDiscrete action")
        actions = np.array([list(map(int, action.split()))], dtype=np.int64)
        env = self._env
        with self._rng():
            obs, rewards, dones, _ = env.step(actions)
            self._done = bool(dones[0])
            if self._done:
                env.world, env.reward_matrices = env.terminal_world, env.terminal_goal
                env.tasks[0] = env.terminal_task
                env.cpu_world = env.world.cpu().numpy()
                obs = env.get_obs()
        self._obs = obs[0]
        # Upstream rewrites disabled element ids to 0 in-place before applying its bonus.
        self._nulls.append(bool(actions[0, 0] == 0))
        self._cells.append(int(np.sum((self._obs[0] == self._obs[1]) * self._obs[2])))
        reward = float(rewards[0])
        self._return += reward
        return Transition(reward, terminated=self._done)

    def success(self):
        return self._done and success(self._calibration, self._cells)

    def metrics(self):
        return {"native_return": self._return,
                "target_fraction": self._cells[-1] / self._goal.area if self._cells else 0.0,
                "target_cells": self._cells.copy(), "null_actions": self._nulls.copy()}

    def fingerprint(self):
        return state_hash({"seed": self._seed, "world": self._env.cpu_world.tobytes(),
                           "goal": self._env.reward_matrices.numpy().tobytes(), "metrics": self.metrics(),
                           "numpy": self._numpy, "torch": self._torch.numpy().tobytes()})

    video_fps = 20

    def frame(self):
        return self._env.pwr.render(self._env.world)

    def close(self):
        if not self._closed:
            self._closed = True
            self._env.close()
