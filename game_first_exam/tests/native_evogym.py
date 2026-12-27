"""Run inside the sim image with task instances mounted read-only at /cases."""
import json
from pathlib import Path
import random

import evogym.envs
import gymnasium as gym
import numpy as np
from adapter import Adapter, BODIES


def compare(instance, actions):
    agent = Adapter(instance)
    seed = instance['seed']
    random.seed(seed)
    native = gym.make(instance['native_env_id'], body=BODIES[instance['body_profile']].copy(),
                      render_mode='rgb_array')
    try:
        random.seed(seed)  # Catcher consumes Python randomness during construction and reset.
        state, _ = native.reset(seed=seed)
        np.testing.assert_array_equal(state, agent.observe()['observation'])
        assert agent.fingerprint() == instance['initial_state_sha256']
        for action in actions:
            result = agent.step(action)
            state, reward, terminated, truncated, _ = native.step(np.fromstring(action, sep=' '))
            np.testing.assert_array_equal(state, agent.observe()['observation'])
            assert result.reward == reward
            assert (agent.native_terminated, agent.native_truncated) == (terminated, truncated)
            for name in (['robot', 'package'] if agent.mode == 'catcher' else ['robot']):
                expected = native.unwrapped.object_pos_at_time(native.unwrapped.get_time(), name)
                np.testing.assert_array_equal(agent._com(name), expected.mean(axis=1))
            if agent.ended:
                assert terminated or truncated or agent.success()
                break
        assert agent.ended
        print(instance['family'], agent.steps, agent.total_reward, agent.success(), terminated, truncated)
        return agent.success()
    finally:
        native.close()
        agent.close()


if __name__ == '__main__':
    for path in sorted(Path('/cases').glob('*/tests/instance.json')):
        data = json.loads(path.read_bytes())
        count = np.isin(BODIES[data['body_profile']], [3, 4]).sum()
        targets = ['0.6', '1.0', '1.1', '1.6'] if data['family'] == 'catcher-medium' else ['1.0']
        for target in targets:
            passed = compare(data, [' '.join([target] * count)] * data['native_max_steps'])
            assert not passed, (data['family'], 'constant control passed', target)
        replay = Path('/actions') / (data['family'].split('-')[0] + '.txt')
        if replay.exists():
            passed = compare(data, replay.read_text().splitlines())
            assert passed, data['family']
