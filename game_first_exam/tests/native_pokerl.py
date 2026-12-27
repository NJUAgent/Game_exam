"""Replay the official PyBoy environment and verify the declared exam timing changes."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"),
                str(ROOT / "game_first_exam/benchmarks/pokerl"), "/srv/pokerl"]
import task_conventions as tc
from adapter import Adapter, ACTIONS
from metric_rules import validate_metrics
from pokemon_env import PokemonRedEnv, PokemonRedWrapper


def compare(task, rom):
    instance = json.loads((task / "tests/instance.json").read_text())
    asset = Path(instance["rom_path"])
    state = task / "environment/sim/roms" / asset.parent.name / (asset.name + ".state")
    shutil.copyfile(state, str(rom) + ".state")
    instance["rom_path"] = str(rom)
    actions = json.loads((task / "solution/actions.json").read_text())
    game = Adapter(instance)
    assert game.fingerprint() == instance["initial_state_sha256"]
    native = PokemonRedEnv(rom_path=str(rom), render_mode="rgb_array", headless=True,
                           training_mode=instance["training_mode"])
    wrapped = PokemonRedWrapper(native, stack_frames=4)
    obs, info = wrapped.reset()
    assert np.array_equal(game.obs, obs) and game.info == info
    # Compare upstream timing before the independent six-tick hold replay.
    first = ACTIONS.index(actions[0])
    stock = wrapped.step(first)
    wrapped.reset()

    def hold(action):
        button = native.action_map[action]
        if action and button:
            native.pyboy.button_press(button)
            native.pyboy.tick(6)
            native.pyboy.button_release(button)
            native.pyboy.tick(21)

    native._take_action = hold
    total = 0.0
    ends = []
    for step, label in enumerate(actions, 1):
        old_run = game.run_index
        move = game.step(label)
        image, reward, terminal, truncated, info = wrapped.step(ACTIONS.index(label))
        if step == 1:
            print(task.name, "first stock vs held image equal", np.array_equal(stock[0], image),
                  "rewards", stock[1], reward, flush=True)
        assert move.reward == reward, (step, move.reward, reward)
        if game.run_index != old_run or game.ended:
            ends.append((step, bool(terminal), bool(truncated)))
        if game.run_index != old_run:
            image, info = wrapped.reset()
        assert np.array_equal(game.obs, image), step
        assert game.info == info, (step, game.info, info)
        assert np.array_equal(game.frame()[:, :, 0], image[:, :, -2])
        assert move.terminated == (step == len(actions)) and not move.truncated
        total += reward
    assert game.success()
    validate_metrics(dict(success=True, steps=step, metrics=game.metrics(), terminated=True,
                          truncated=False, **{"return": total}), instance)
    print(task.name, step, total, "upstream flags at exam objectives", ends, flush=True)
    game.close()
    wrapped.close()


if __name__ == "__main__":
    for task in tc.iter_tasks():
        if task.parent.name == "pokerl":
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "PokemonRed.gb"
                shutil.copyfile(sys.argv[1], path)
                compare(task, path)
