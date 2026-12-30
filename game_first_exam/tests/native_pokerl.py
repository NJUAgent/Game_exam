"""Compare the adapter to the unmodified pinned PyBoy wrapper, one input at a time."""
import base64
import json
import shutil
import sys
import tempfile
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"),
                str(ROOT / "game_first_exam/benchmarks/pokerl"), "/srv/pokerl"]
import task_conventions as tc
from adapter import Adapter
from metric_rules import validate_metrics
from pokemon_env import PokemonRedEnv, PokemonRedWrapper


def same_state(game, obs, info):
    assert np.array_equal(game.obs, obs) and game.info == info
    assert np.array_equal(game.frame()[:, :, 0], obs[:, :, -2])
    public = game.observe()
    stack = zlib.decompress(base64.b64decode(public["stack_uint8_zlib_base64"]))
    assert stack == obs.tobytes()


EXPECTED_HP = {"rival-battle": 9, "story-run": 4, "starter-sweep": 9}


def compare(task, rom, *, defeat=False):
    instance = json.loads((task / "tests/instance.json").read_text())
    asset = Path(instance["rom_path"])
    state = task / "environment/sim/roms" / asset.parent.name / (asset.name + ".state")
    shutil.copyfile(state, str(rom) + ".state")
    instance["rom_path"] = str(rom)
    actions = json.loads((task / "solution/actions.json").read_text())
    if defeat:
        # Unlike the winning route with four idle frames, A alone loses.
        actions = ["a"] * 629
    game = Adapter(instance)
    assert game.fingerprint() == instance["initial_state_sha256"]
    native = PokemonRedEnv(rom_path=str(rom), render_mode="rgb_array", headless=True,
                           training_mode=instance["training_mode"])
    wrapped = PokemonRedWrapper(native, stack_frames=4)
    obs, info = wrapped.reset()
    same_state(game, obs, info)
    total = 0.0
    ends = []
    buttons = ["noop", "up", "down", "left", "right", "a", "b"]
    assert game.spec()["action_schema"]["enum"] == buttons and native.action_space.n == len(buttons)
    for step, label in enumerate(actions, 1):
        old_run = game.run_index
        move = game.step(label)
        image, reward, terminal, truncated, info = wrapped.step(buttons.index(label))
        assert move.reward == reward, (step, move.reward, reward)
        assert move.terminated == terminal and move.truncated == truncated
        if game.run_index != old_run or game.ended:
            ends.append((step, bool(terminal), bool(truncated)))
        if game.run_index != old_run:
            assert game.run_results[-1]["won"]
            image, info = wrapped.reset()
        same_state(game, image, info)
        assert (move.terminated or move.truncated or move.policy_stop) == (step == len(actions))
        total += reward
    assert game.success() == (not defeat)
    assert game.metrics()["completion_score"] == (0 if defeat else 100)
    if instance["family"] in EXPECTED_HP:
        expected = 0 if defeat else EXPECTED_HP[instance["family"]]
        hp = 256 * int(native.memory.read_byte(0xD16C)) + int(native.memory.read_byte(0xD16D))
        assert hp == expected == game.metrics()["battle_hp_at_end"]
        assert game.rival_battle_won == (not defeat) and game.battle_ended
        assert not info["in_battle"]
        if defeat:
            assert abs(total - 188.9) < 1e-8 and move.policy_stop
    reason = "native_terminated" if terminal else "policy_stop"
    validate_metrics(dict(success=game.success(), steps=step, metrics=game.metrics(), terminated=terminal,
                          truncated=truncated, reason=reason, **{"return": total}), instance)
    print(task.name, step, total, reason, ends, game.battle_hp_at_end, game.success(), flush=True)
    game.close()
    wrapped.close()


if __name__ == "__main__":
    for task in tc.iter_tasks():
        if task.parent.name == "pokerl":
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "PokemonRed.gb"
                shutil.copyfile(sys.argv[1], path)
                compare(task, path)
                if task.name.startswith("pokerl-rival-battle-"):
                    compare(task, path, defeat=True)
