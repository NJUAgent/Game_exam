"""Run in the sim image with /repo mounted read-only and networking disabled."""
import json
from pathlib import Path
import random
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'benchmarks/sapai'), str(ROOT / 'runtime')]
from adapter import Adapter
from sapai_gym import SuperAutoPetsEnv
from sapai_gym.opponent_gen.opponent_generators import (
    biggest_numbers_horizontal_opp_generator, random_opp_generator)


def direct(instance, actions):
    """Replay the accepted public actions against fresh upstream objects."""
    seeds = instance['run_seeds'] or [instance['opponent_seed']]
    make = random_opp_generator if instance['opponent'] == 'random' else biggest_numbers_horizontal_opp_generator
    for seed, history in zip(seeds, actions, strict=True):
        random.seed(seed)
        np.random.seed(seed)
        pool = make(25)
        env = SuperAutoPetsEnv(lambda n: pool, valid_actions_only=False)
        obs = env.reset()
        for before, legal, action, after, reward, done in history:
            np.testing.assert_array_equal(obs, before)
            assert sorted(env._avail_actions()) == legal
            obs, native_reward, native_done, _ = env.step(action)
            np.testing.assert_array_equal(obs, after)
            assert reward == native_reward and done == native_done
        env.close()


def check(task):
    instance = json.loads((task / 'environment/sim/instance.json').read_text())
    source = (task / 'solution/solve.sh').read_text().split("<<'PY'\n")[1].split("\nPY\n")[0]
    namespace = {'__name__': 'baseline'}
    exec(source, namespace)
    class Observed(Adapter):
        def _start_run(self, index):
            super()._start_run(index)
            step = self.env.step

            def trace(action):
                result = step(action)
                self.last_native = result
                return result

            self.env.step = trace

    adapter = Observed(instance)
    initial = adapter.fingerprint()
    print(task.name, initial, flush=True)
    actions = [[] for _ in range(instance['runs'])]
    while not adapter.ended:
        data = adapter.observe()
        assert not adapter.is_legal_action("999")
        assert data == adapter.observe()
        index = adapter.run_index
        choice = namespace['choose'](data)
        assert adapter.is_legal_action(str(choice))
        transition = adapter.step(str(choice))
        after, reward, done, _ = adapter.last_native
        if adapter.run_index == index:
            assert transition.terminated == bool(done)
            np.testing.assert_array_equal(adapter.observe()['native_observation'], after)
        actions[index].append((data['native_observation'], data['legal_actions'], choice,
                               after, transition.reward, bool(done)))
    print(adapter.metrics(), flush=True)
    adapter.close()
    direct(instance, actions)
    assert initial == instance['initial_state_sha256']


if __name__ == '__main__':
    for path in sorted((ROOT / 'tasks/sapai').glob('sapai-*/')):
        check(path)
