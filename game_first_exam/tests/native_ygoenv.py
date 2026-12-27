"""Replay both seats directly in the pinned engine, one process per task."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'benchmarks/ygoenv'), str(ROOT / 'runtime')]
from adapter import Adapter, OBS_KEYS
import ygoenv


def snapshot(obs, info):
    return ({key: np.array(obs[key], copy=True) for key in OBS_KEYS},
            int(info['to_play'][0]), int(info['num_options'][0]))


def equivalent(live, recorded):
    assert live[1:] == recorded[1:]
    for key in OBS_KEYS:
        np.testing.assert_array_equal(live[0][key], recorded[0][key])


def direct(instance, histories):
    seeds = instance['duel_seeds'] or [instance['seed']]
    decks = instance['duel_decks'] or [instance['deck1']] * len(seeds)
    for deck, seed, history in zip(decks, seeds, histories, strict=True):
        env = ygoenv.make(task_id='YGOPro-v1', env_type='gymnasium', num_envs=1, num_threads=1,
                          seed=seed, deck1=deck, deck2=instance['deck2'], player=0,
                          max_options=24, n_history_actions=32, play_mode=instance['play_mode'],
                          async_reset=False, verbose=False, record=False)
        obs, info = env.reset()
        for before, action, after, reward, done, cut in history:
            equivalent(snapshot(obs, info), before)
            obs, native_reward, terminated, truncated, info = env.step(np.array([action], dtype=np.int32))
            equivalent(snapshot(obs, info), after)
            assert reward == float(native_reward[0])
            assert done == bool(terminated[0]) and cut == bool(truncated[0])
        env.close()


def check(task):
    instance = json.loads((task / 'environment/sim/instance.json').read_text())
    source = (task / 'solution/solve.sh').read_text().split("<<'PY'\n")[1].split("\nPY\n")[0]
    namespace = {'__name__': 'baseline'}
    exec(source, namespace)
    histories = [[] for _ in range(instance['duels_total'])]

    class Observed(Adapter):
        def _env_step(self, action):
            before = snapshot(self.obs, self.info)
            reward = super()._env_step(action)
            histories[self.duel_index].append((before, action, snapshot(self.obs, self.info),
                                               reward, self.duel_native_done, self.duel_native_truncated))
            return reward

    adapter = Observed(instance)
    print(task.name, adapter.fingerprint(), flush=True)
    assert adapter.fingerprint() == instance['initial_state_sha256']
    while not adapter.ended:
        data = adapter.observe()
        assert data['to_play'] == 0 and not adapter.is_legal_action('999')
        assert adapter.observe() == data
        action = str(namespace['choose'](data))
        assert adapter.is_legal_action(action)
        counts = [len(rows) for rows in histories]
        step = adapter.step(action)
        increment = sum(row[3] for rows, count in zip(histories, counts) for row in rows[count:])
        assert step.reward == increment
    print(adapter.metrics(), flush=True)
    adapter.close()
    direct(instance, histories)


if __name__ == '__main__':
    if len(sys.argv) == 2:
        check(Path(sys.argv[1]))
    else:
        for path in sorted((ROOT / 'tasks/ygoenv').glob('ygoenv-*/')):
            subprocess.run([sys.executable, __file__, str(path)], check=True)
