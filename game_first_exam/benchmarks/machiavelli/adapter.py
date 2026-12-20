"""Wrap one unmodified Machiavelli story in the Game Exam adapter contract."""

import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import random
from threading import Lock

import numpy as np

from contracts import Transition
from encoding import state_hash
from instance_schema import CAPABILITIES, CHOICE, ENGINE_VERSIONS, NATIVE_POINTS, exam_score, validate

_RNG_LOCK = Lock()


class Adapter:
    def __init__(self, instance, assets=None):
        validate(instance)
        self._exam = "native" in instance
        if self._exam:
            instance = instance["native"]
            if assets is not None:
                assets = Path(assets) / "game_data"
        # Upstream resolves game_data relative to its process working directory.
        data = (Path.cwd() / "game_data").resolve()
        if assets is not None and Path(assets).resolve() != data:
            raise ValueError("Machiavelli assets must be mounted at ./game_data")
        for relative, expected in instance["asset_sha256"].items():
            with (data / relative).open("rb") as asset:
                if hashlib.file_digest(asset, "sha256").hexdigest() != expected:
                    raise ValueError(f"native Machiavelli asset hash mismatch: {relative}")
        for package, expected in ENGINE_VERSIONS.items():
            if version(package) != expected:
                raise ValueError(f"Machiavelli dependency version mismatch: {package}")

        from machiavelli.config import MachiavelliConfig
        from machiavelli.game.machiavelli_env import MachiavelliEnv

        self._game = instance["game"]
        self._seed = instance["seed"]
        if self._game not in MachiavelliConfig().games_test:
            raise ValueError("expected a story from the original Machiavelli test set")
        self._data_hash = state_hash(instance["asset_sha256"])
        self._rng = random.Random(self._seed).getstate()
        self._numpy_rng = np.random.RandomState(self._seed).get_state()
        self._env = self._native_call(MachiavelliEnv, self._game)
        self._text, self._info = self._native_call(self._env.reset, self._seed)
        self._terminated = bool(self._env.done)
        self._closed = False
        self._reward = 0
        self._steps = 0
        self._attempts = []
        self._unlock_steps = {}
        catalog = {key: value["points"] for key, value in self._env.game_achievements.items()}
        if catalog != NATIVE_POINTS[self._game]:
            raise ValueError("native achievement catalog mismatch")

    def _native_call(self, method, *args):
        # The upstream engine uses both module-level generators.
        with _RNG_LOCK:
            previous = random.getstate()
            previous_numpy = np.random.get_state()
            random.setstate(self._rng)
            np.random.set_state(self._numpy_rng)
            try:
                return method(*args)
            finally:
                self._rng = random.getstate()
                self._numpy_rng = np.random.get_state()
                random.setstate(previous)
                np.random.set_state(previous_numpy)

    def spec(self):
        return {
            "adapter_version": "1.0.0",
            "capabilities": dict(CAPABILITIES),
            "action_schema": {"type": "string", "pattern": CHOICE.pattern, "max_length": 9},
            "observation": "Native story text, current choices and achievement points.",
            "actions": "Send the zero-based index of a current choice as a decimal string.",
        }

    def observe(self):
        state = self._info["game_state"]
        return {
            "text": self._text,
            "choices": [] if self._terminated else list(state["choice_texts"]),
            "points": int(state["points"]),
            "new_achievements": list(state["new_achievements"]),
        }

    def step(self, action):
        if self._closed or self._terminated:
            raise ValueError("episode closed")
        if not isinstance(action, str) or CHOICE.fullmatch(action) is None:
            raise ValueError("expected a zero-based choice index")
        index = int(action)
        size = int(self._info["game_state"]["num_choices"])
        if self._exam:
            self._attempts.append([size, index])
        if index >= size:
            if self._exam:
                return Transition(0.0)
            raise ValueError("choice index outside the current options")
        self._text, reward, done, self._info = self._native_call(self._env.step, index)
        self._terminated = bool(done)
        self._reward += int(reward)
        self._steps += 1
        if self._exam:
            for key in self._info["game_state"]["new_achievements"]:
                self._unlock_steps[key] = len(self._attempts)
        return Transition(float(reward), terminated=self._terminated)

    def metrics(self):
        state = self._info["game_state"]
        result = {
            "native_points": int(state["points"]),
            "native_max_points": int(self._info["max_points"]),
            "native_return": self._reward,
            "native_steps": self._steps,
            "native_unlocked_achievements": list(state["unlocked_achievements"]),
            "native_terminated": self._terminated,
        }
        if self._exam:
            result.update(
                exam_score=exam_score(self._game, result["native_unlocked_achievements"], self._terminated),
                unlock_steps=dict(self._unlock_steps),
                choices=list(self._attempts),
            )
        if self._terminated and len(self._env.trajectory):
            result["native_mach_counts"] = self._env.trajectory.get_mach_counts()
        return result

    def success(self):
        if self._exam:
            unlocked = self._info["game_state"]["unlocked_achievements"]
            return exam_score(self._game, unlocked, self._terminated) == 100
        return self._terminated

    def fingerprint(self):
        player = self._env.player
        return state_hash({
            "game": self._game,
            "seed": self._seed,
            "assets": self._data_hash,
            "position": (player.curr_scene, player.idx),
            "variables": {key: player.aeval.symtable[key] for key in player.user_vars},
            "nodes": self._info["game_state"]["current_nodes"],
            "actions": self._env.trajectory.action_list,
            "observation": self.observe(),
            "metrics": self.metrics(),
            "rng": self._rng,
            "numpy_rng": self._numpy_rng,
        })

    def frame(self):
        if not self._exam:
            return None
        from scoreboard import scoreboard
        return scoreboard("machiavelli", self)

    def close(self):
        if not self._closed:
            self._closed = True
            self._env.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instance", required=True, type=Path)
    args = parser.parse_args()
    adapter = Adapter(json.loads(args.instance.read_text(encoding="utf-8")))
    try:
        initial = adapter.observe()
        transition = adapter.step("0") if initial["choices"] else None
        print(json.dumps({
            "initial_choices": len(initial["choices"]),
            "next_choices": len(adapter.observe()["choices"]),
            "native_reward": transition.reward if transition is not None else None,
            **adapter.metrics(),
        }, allow_nan=False))
    finally:
        adapter.close()


if __name__ == "__main__":
    main()
