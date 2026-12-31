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
            assert (result.terminated, result.truncated) == (terminated, truncated)
            assert result.policy_stop == (agent.success() and not (terminated or truncated))
            assert agent.ended == (terminated or truncated or agent.success()
                                   or agent.steps == instance['max_steps'])
            for name in (['robot', 'package'] if agent.mode == 'catcher' else ['robot']):
                expected = native.unwrapped.object_pos_at_time(native.unwrapped.get_time(), name)
                np.testing.assert_array_equal(agent._com(name), expected.mean(axis=1))
            if agent.ended:
                break
        assert agent.ended
        print(instance['family'], agent.steps, agent.total_reward, agent.success(), terminated, truncated)
        return agent.success()
    finally:
        native.close()
        agent.close()


def passive_controls(count, steps):
    neutral = ' '.join(['1.0'] * count)
    for target in ('0.6', '1.0', '1.1', '1.6'):
        yield f'constant {target}', [' '.join([target] * count)] * steps
    # A fixed asymmetric posture or an initial impulse can cause drift even on flat ground.
    for phase in (0, 1):
        action = ' '.join('1.6' if i % 2 == phase else '0.6' for i in range(count))
        yield f'fixed alternating {phase}', [action] * steps
        yield f'one impulse {phase}', [action] + [neutral] * (steps - 1)


if __name__ == '__main__':
    cases = sorted(Path('/cases').glob('*/tests/instance.json'))
    assert cases, 'mount task instances at /cases'
    for path in cases:
        data = json.loads(path.read_bytes())
        count = int(np.isin(BODIES[data['body_profile']], [3, 4]).sum())
        for label, actions in passive_controls(count, data['native_max_steps']):
            print(label, end=' ')
            passed = compare(data, actions)
            assert not passed, (data['family'], 'passive control passed', label)
        replay = path.parents[1] / 'solution/actions.txt'
        print('calibration', end=' ')
        assert compare(data, replay.read_text().splitlines()), data['family']
