"""Compare adapter episodes to the pinned native CREATE checkout in the sim image."""
import json
from pathlib import Path
import sys

import gym
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "runtime"), str(ROOT / "benchmarks" / "create"), "/srv/create"]
from adapter import Adapter, allowed_actions
from create_game import CreateGameSettings
from metric_rules import validate_metrics


def compare(task):
    instance = json.loads((task / "environment/sim/instance.json").read_text())
    actions = json.loads((task / "solution/actions.json").read_text())
    adapter = Adapter(instance)  # Also registers the exam JSON for Chain.
    game = gym.make(instance["native_env_id"])
    try:
        game.set_settings(CreateGameSettings(
            action_random_sample=False, action_set_size=None,
            get_allowed_actions_fn=allowed_actions,
            max_num_steps=instance["native_max_steps"] - 1,
            high_res_width=336, high_res_height=336,
            screen_width=84, screen_height=84, render_width=84, render_height=84,
            with_subgoals=True,
        ))
        game.seed(instance["seed"])
        game.reset()
        assert adapter.fingerprint() == instance["initial_state_sha256"]
        assert not adapter.is_legal_action("999 0 0")
        assert not adapter.is_legal_action("0 2 0")
        assert adapter.fingerprint() == instance["initial_state_sha256"]
        assert [tool["tool_id"] for tool in adapter.observe()["tools"]] == list(game.inventory)
        total = 0
        for step, action in enumerate([None] + actions):
            if step:
                tool, x, y = action.split()
                _, reward, done, _ = game.step([int(tool), float(x), float(y)])
                total += reward
                result = adapter.step(action)
                assert (result.reward, result.terminated, result.truncated) == (reward, done, False)
                assert result.policy_stop == bool(game.goal_hit and not done)
                assert bool(game.goal_hit or done) == (step == len(actions))
            np.testing.assert_array_equal(adapter.frame(), game.render("rgb_array_high"))
            for name in ("marker_obj", "target_obj"):
                if hasattr(game, name) and getattr(game, name) is not None:
                    assert getattr(game, name).body.position == getattr(adapter.env, name).body.position
            assert adapter.observe()["placed_tools"] == len(game.placed_tools)
            assert adapter.goal_hit == int(game.goal_hit > 0)
            assert adapter.target_hit == int(game.target_hit > 0)
        assert adapter.success()
        final = dict(terminated=bool(done), truncated=False, success=True,
                     reason="native_terminated" if done else "policy_stop",
                     metrics=adapter.metrics(), steps=step)
        final["return"] = total
        validate_metrics(final, instance)
        print(task.name, step, total, final["reason"], "PASS", flush=True)
    finally:
        game.close()
        adapter.close()


if __name__ == "__main__":
    for path in sorted((ROOT / "tasks/create").glob("*/task.toml")):
        compare(path.parent)
