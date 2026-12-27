"""Seeded CREATE comparison against a second, independently configured Gym instance.

Run with the simulator dependencies and CREATE_DIR / CREATE_COMMIT_FILE set.
Only the level registration is shared for the custom Chain exam.
"""
import base64
import io
import json
from pathlib import Path
import random
import sys

import gym
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "runtime"), str(ROOT / "benchmarks/create")]
from adapter import Adapter
from metric_rules import validate_metrics


def compare(task, mode):
    instance = json.loads((task / "environment/sim/instance.json").read_text())
    actions = json.loads((task / "solution/actions.json").read_text())
    if mode == "no_op":
        actions = ["0 0 0"] * 31
    elif mode == "blocked":
        wait = actions.index("0 0 0")
        actions[wait] = actions[wait - 1]

    seed = instance["seed"]
    random.seed(999)
    np.random.seed(999)
    adapter = Adapter(instance)
    from create_game import CreateGameSettings

    random.seed(seed)
    np.random.seed(seed)
    game = gym.make(instance["native_env_id"])
    try:
        game.set_settings(CreateGameSettings())
        game.seed(seed)
        frame = game.reset()
        assert adapter.fingerprint() == instance["initial_state_sha256"]
        assert not adapter.is_legal_action("40 0 0")
        assert not adapter.is_legal_action("0 nan 0")
        assert adapter.is_legal_action("1 2 0")  # Native clipping.
        assert len(game.inventory) == 40
        assert [t["tool_id"] for t in adapter.observe()["tools"]] == list(game.inventory)
        assert adapter.observe()["tools"][0]["type"] == "no_op"
        total, first_goal, done = 0, None, False
        for step, action in enumerate([None] + actions):
            if step:
                tool, x, y = action.split()
                frame, reward, done, _ = game.step([int(tool), float(x), float(y)])
                total += reward
                result = adapter.step(action)
                assert result.reward == reward and result.terminated == done
                assert not result.truncated and not result.policy_stop
                assert adapter.ended == done
                if game.goal_hit and first_goal is None:
                    first_goal = step
                assert adapter.goal_hit_step == first_goal
            obs = adapter.observe()
            image = Image.open(io.BytesIO(base64.b64decode(obs["image_png_base64"])))
            assert frame.shape == (84, 84, 3)
            np.testing.assert_array_equal(image, frame)
            audit = adapter.frame()
            assert audit.shape == (1024, 1024, 3)
            np.testing.assert_array_equal(audit, game.render("rgb_array_high"))
            assert adapter.observe() == obs
            for name in ("marker_obj", "target_obj"):
                if getattr(game, name, None) is not None:
                    assert getattr(game, name).body.position == getattr(adapter.env, name).body.position
            assert obs["placed_tools"] == len(game.placed_tools)
            assert adapter.goal_hit == int(game.goal_hit > 0)
            assert adapter.target_hit == int(game.target_hit > 0)
            if done:
                break
        assert done and adapter.success() == (mode != "no_op")
        assert adapter.blocked_actions == int(mode == "blocked")
        if first_goal is not None:
            assert first_goal < step == len(actions)
        final = dict(terminated=True, truncated=False, success=adapter.success(),
                     reason="native_terminated", metrics=adapter.metrics(), steps=step)
        final["return"] = total
        validate_metrics(final, instance)
        print(task.name, mode, first_goal, step, total, final["metrics"]["completion_score"], flush=True)
        return total
    finally:
        game.close()
        adapter.close()


if __name__ == "__main__":
    tasks = sorted((ROOT / "tasks/create").glob("*/task.toml"))
    assert len(tasks) == 4
    for path in tasks:
        normal = compare(path.parent, "reference")
        compare(path.parent, "no_op")
        blocked = compare(path.parent, "blocked")
        np.testing.assert_allclose(blocked, normal - 0.01)
