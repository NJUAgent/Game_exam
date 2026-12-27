"""Compare each public move and automatic reply to a second, unwrapped ptcg-engine game.

Run in the pinned sim image with the ptcg tasks mounted read-only at /cases.
Only local opponent policies are exercised. No inference or external calls.
"""
import json
from pathlib import Path
import random
from unittest.mock import patch

import ptcg
from ptcg.core.enums import PlayerId

from adapter import Adapter, DECKS


def compare(instance):
    seed = instance["seed"]
    rng = random.Random(seed)
    native = ptcg.PokemonTCG(seed=seed, deck1=rng.choice(DECKS), deck2=rng.choice(DECKS),
                             record_game=False, expose_full_state=True)
    reset, step = ptcg.PokemonTCG.reset, ptcg.PokemonTCG.step
    choices_by_position = []
    increments = []
    opponent = random.Random(seed + 1)
    random_turn = False

    def check(game, actual, expected):
        nonlocal random_turn
        obs, reward, done, info = actual
        random_turn = (instance["opponent_policy"] == "random" and
                       info.get("turn") != PlayerId.PLAYER1 and not info.get("is_choosing_card"))
        ref_obs, ref_reward, ref_done, ref_info = expected
        assert (reward, done) == (ref_reward, ref_done)
        assert obs == ref_obs
        for key in ("winner", "turn", "is_choosing_card"):
            assert info.get(key) == ref_info.get(key)
        assert game.observe(PlayerId.PLAYER1) == native.observe(PlayerId.PLAYER1)
        choices = info["raw_available_actions"] if not done else []
        options = ref_info["raw_available_actions"] if not done else []
        assert [a.to_nl() for a in choices] == [a.to_nl() for a in options]
        choices_by_position[:] = list(zip(choices, options))
        return actual

    def checked_reset(game):
        return check(game, reset(game), reset(native))

    def checked_step(game, action):
        assert choices_by_position, type(action)
        # The engine may materialize new action objects when reading the legal list.
        matches = [b for a, b in choices_by_position
                   if type(a) is type(action) and a.to_nl() == action.to_nl()]
        assert matches, (action.to_nl(), [a.to_nl() for a, _ in choices_by_position])
        reference_action = opponent.choice(choices_by_position)[1] if random_turn else matches[0]
        assert reference_action.to_nl() == action.to_nl()
        result = check(game, step(game, action), step(native, reference_action))
        increments.append(float(result[1]))
        return result

    with patch.object(ptcg.PokemonTCG, "reset", checked_reset), patch.object(
            ptcg.PokemonTCG, "step", checked_step):
        game = Adapter(instance)
        try:
            assert game.fingerprint() == instance["initial_state_sha256"]
            while not game.done and game.steps < instance["max_steps"]:
                before = len(increments)
                transition = game.step("0")
                assert abs(transition.reward - sum(increments[before:])) < 1e-9
                assert transition.terminated == game.done and not transition.truncated
                assert game.observe()["done"] == game.done
            assert game.done
            print(instance["family"], game.steps, len(increments), game.success())
        finally:
            game.close()
            if hasattr(native, "close"):
                native.close()


if __name__ == "__main__":
    cases = sorted(Path("/cases").glob("*/tests/instance.json"))
    assert cases, "mount task instances at /cases"
    for case in cases:
        data = json.loads(case.read_text())
        if data["opponent_policy"] != "llm":
            compare(data)
