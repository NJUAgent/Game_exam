"""Compare every duel with a second native C game using identical joint inputs."""
import json
from pathlib import Path

import footsiesgym
import numpy as np
from adapter import Adapter
from metric_rules import validate_metrics


def compare(instance, actions=None):
    game = Adapter(instance)
    assert game.fingerprint() == instance['initial_state_sha256']
    try:
        while not game.ended:
            native = footsiesgym.make(backend='c', device='cpu', headless=True,
                                      max_t=4000, frame_skip=4, action_delay=8,
                                      use_special_charge_action=False,
                                      return_fight_state_in_infos=True)
            try:
                obs, infos = native.reset(seed=instance['seed'])
                np.testing.assert_equal(game.obs, obs)
                np.testing.assert_equal(game.infos, infos)
                original = game.env.step

                def checked(actions):
                    result = original(actions)
                    expected = native.step(actions)
                    np.testing.assert_equal(result, expected)
                    return result

                game.env.step = checked
                phase = game.phase_index
                while not game.ended and phase == game.phase_index:
                    view = game.observe()
                    np.testing.assert_array_equal(view['features'], np.ravel(game.obs['p1']))
                    assert not any(k.startswith(('p2_special_attack', 'p2_would_next_')) for k in view['state'])
                    game.step('forward_attack' if actions is None else actions[game.steps])
            finally:
                native.close()
        if actions is not None:
            assert game.success() and game.steps == len(actions)
        metrics = game.metrics()
        validate_metrics({'success': game.success(), 'metrics': metrics, 'return': game.total['p1'],
                          'steps': game.steps, 'terminated': game.native_done,
                          'truncated': game.truncated}, instance)
        print(instance['family'], game.steps, metrics['phases_played'], metrics['phases_won'], game.total)
    finally:
        game.close()


if __name__ == '__main__':
    for path in sorted(Path('/cases').glob('*/tests/instance.json')):
        instance = json.loads(path.read_bytes())
        compare(instance)
        replay = Path('/actions') / (instance['family'] + '.txt')
        if replay.is_file():
            compare(instance, replay.read_text().splitlines())
