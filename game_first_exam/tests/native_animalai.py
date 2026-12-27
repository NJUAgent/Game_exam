"""Compare all public fields and step outcomes to a separate Unity session.

Run inside the pinned simulator image under Xvfb, with the game_first_exam
directory mounted read-only for this development check.
"""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
from animalai.environment import AnimalAIEnvironment
from animalai.wrappers.animalai_gymnasium import AnimalAIGymnasiumWrapper

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "runtime"), str(ROOT / "benchmarks" / "animalai")]
from adapter import Adapter, YAMLS
from metric_rules import validate_metrics

ACTIONS = ["noop", "right", "left", "forward", "forward_right", "forward_left",
           "backward", "backward_right", "backward_left"]


def native(instance, actions):
    with TemporaryDirectory() as folder:
        arena = Path(folder) / "arena.yaml"
        arena.write_text(YAMLS[instance["family"]])
        engine = AnimalAIEnvironment(
            base_port=5010, arenas_configurations=str(arena), play=False,
            useCamera=True, resolution=84, grayscale=False,
            useRayCasts=True, raysPerSide=2, rayMaxDegrees=60, no_graphics=False,
            seed=instance["seed"], targetFrameRate=-1, timeout=120,
        )
        gym = AnimalAIGymnasiumWrapper(engine, include_camera=True, include_rays=True)
        try:
            obs, _ = gym.reset()
            trace = [(obs, 0, False, False)]
            for action in actions:
                pair = divmod(ACTIONS.index(action), 3)
                obs, reward, terminal, truncated, _ = gym.step(np.array(pair, dtype=np.int32))
                trace.append((obs, reward, terminal, truncated))
                if terminal or truncated:
                    break
            return trace
        finally:
            gym.close()


def compare(task):
    instance = json.loads((task / "environment/sim/instance.json").read_text())
    actions = json.loads((task / "solution/actions.json").read_text())
    trace = native(instance, actions)
    adapter = Adapter(instance)
    try:
        assert len(trace) == len(actions) + 1
        assert adapter.fingerprint() == instance["initial_state_sha256"]
        drift = {}
        for step, (obs, reward, terminal, truncated) in enumerate(trace):
            if step:
                result = adapter.step(actions[step - 1])
                assert (result.reward, result.terminated, result.truncated) == (reward, terminal, truncated)
            public = adapter.observe()
            for key in ("rays", "position", "velocity", "health"):
                np.testing.assert_array_equal(np.ravel(public[key]), np.ravel(adapter.obs[key]))
                delta = np.max(np.abs(np.ravel(public[key]) - np.ravel(obs[key])))
                drift[key] = max(drift.get(key, 0.0), float(delta))
            camera = np.asarray(obs["camera"])
            if camera.shape[0] == 3:
                camera = camera.transpose(1, 2, 0)
            image = (camera * 255).astype(np.uint8)
            assert image.shape == adapter.frame().shape
            drift["camera_mae"] = max(drift.get("camera_mae", 0.0),
                                      float(np.abs(image.astype(float) - adapter.frame()).mean()))
            raw = adapter.obs["camera"]
            if raw.shape[0] == 3:
                raw = raw.transpose(1, 2, 0)
            np.testing.assert_array_equal(adapter.frame(), (raw * 255).astype(np.uint8))
            assert adapter.observe() == public
        # Independent Unity processes can differ slightly in floating point contacts.
        assert max(drift[key] for key in ("rays", "position", "velocity", "health")) < 1e-3, drift
        assert drift["camera_mae"] < 1.0, drift
        assert adapter.success() and terminal and not truncated
        final = dict(terminated=True, truncated=False, success=True,
                     metrics=adapter.metrics(), steps=step)
        final["return"] = sum(row[1] for row in trace)
        validate_metrics(final, instance)
        print(task.name, step, final["return"], len(public["rays"]), drift, "PASS", flush=True)
    finally:
        adapter.close()


if __name__ == "__main__":
    for path in sorted((ROOT / "tasks/animalai").glob("*/task.toml")):
        compare(path.parent)
