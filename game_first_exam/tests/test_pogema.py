"""Native parity, per-role inputs, scoring and policy lifecycle for the default environment."""
from contextlib import ExitStack
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import sys

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / 'game_first_exam/benchmarks/pogema'
sys.path[:0] = [str(ROOT / 'scripts'), str(BENCH / 'vendor'), str(BENCH), str(ROOT / 'game_first_exam/runtime')]
import numpy as np
from adapter import Adapter
from game_schemas import load_schema
from grade import grade
from metric_rules import validate_metrics
from pogema import GridConfig, pogema_v0
from policy_server import PolicyGame
from role_client import Roles
from worker import LIMITS, POLICY, Role
from pydantic_monty import Monty

load_schema('pogema')
TASKS = ROOT / 'game_first_exam/tasks/pogema'


class NativeEquivalence(unittest.TestCase):
    def compare(self, family, seed=None, waiting=False):
        task = TASKS / f'pogema-{family}-i01-standard'
        instance = json.loads((task / 'tests/instance.json').read_text())
        if seed is not None:
            instance['seed'] = seed
        adapter = Adapter(instance)
        self.addCleanup(adapter.close)
        if seed is None:
            self.assertEqual(adapter.fingerprint(), instance['initial_state_sha256'])
        native = pogema_v0(GridConfig(size=instance['size'], num_agents=instance['num_agents'], seed=instance['seed']))
        self.addCleanup(native.close)
        views, _ = native.reset(seed=instance['seed'])
        spec = importlib.util.spec_from_file_location('reference', task/'solution/policy.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        policies = [module.Policy() for _ in views]
        current_moves = []
        def decide(local_views, arrival_steps):
            for i, view in enumerate(local_views):
                np.testing.assert_array_equal(view, views[i])
                self.assertEqual(view.shape, (3,11,11))
            current_moves[:] = [0 if waiting or t is not None else policy.act(view.tolist())
                                for t,policy,view in zip(arrival_steps,policies,local_views,strict=True)]
            return current_moves
        adapter.roles.actions = decide
        while True:
            before = adapter.fingerprint()
            self.assertEqual(adapter.observe(), {'tick': adapter.tick})
            adapter.frame()
            self.assertEqual(adapter.fingerprint(), before)
            transition = adapter.step('advance')
            views, rewards, term, trunc, info = native.step(current_moves)
            self.assertEqual(transition.reward, sum(rewards))
            self.assertEqual(transition.terminated, all(term))
            self.assertEqual(transition.truncated, all(trunc))
            self.assertEqual([x is not None for x in adapter.arrivals], list(term))
            if all(term) or all(trunc):
                break
        self.assertEqual(adapter.native, info[0]['metrics'])
        return adapter.native['ISR'], adapter.native['CSR'], adapter.tick

    def test_frozen_tasks_and_partial_native_score(self):
        self.assertEqual(self.compare('small'), (1, 1, 18))
        self.assertEqual(self.compare('practice16', seed=41), (1, 1, 48))
        self.assertEqual(self.compare('practice16', seed=43), (15/16, 0, 64))
        self.assertEqual(self.compare('practice16', seed=41, waiting=True), (0, 0, 64))

    def test_policy_upload_seals_and_retries(self):
        roles = Roles()
        roles.install('class Policy: pass')
        first = roles.digest
        roles.install('class Policy: pass')
        self.assertEqual(first, roles.digest)
        with self.assertRaises(ValueError):
            roles.install('class Policy: pass # new')
        with self.assertRaises(ValueError):
            Roles().install('a'*8193)

    def test_policy_error_is_a_valid_end_before_a_native_step(self):
        cfg = json.loads(next(TASKS.glob('*small*/tests/instance.json')).read_text())
        with tempfile.TemporaryDirectory() as output:
            g = PolicyGame.open(Adapter, cfg, None, output)
            self.addCleanup(g.adapter.close)
            body = {'action':'advance', 'expected_step':0, 'request_id':'first'}
            self.assertTrue(g.submit(body)['done'])
            self.assertEqual(g.submit(body)['step'], 0)
            self.assertEqual(g.final['reason'], 'agent_finished')
            self.assertTrue(g.final['metrics']['policy_failed'])
            self.assertEqual(grade(g.final, cfg, validate_metrics)['primary_score'], 0)
            bad = copy.deepcopy(g.final)
            bad['metrics']['ISR'] = 0.25
            with self.assertRaises(ValueError):
                grade(bad, cfg, validate_metrics)


class RoleIsolation(unittest.TestCase):
    def test_independent_interpreter_memory_and_capabilities(self):
        source = '''
class Policy:
    def __init__(self):
        self.previous = None

    def act(self, obs):
        import time
        assert time.monotonic() == 946684800.0
        allowed = True
        try:
            open('/etc/hostname').read()
        except PermissionError:
            allowed = False
        assert not allowed
        available = True
        try:
            import socket
        except ImportError:
            available = False
        assert not available
        if self.previous is None:
            self.previous = obs[0][0][0]
            return 0
        return self.previous
'''
        for count in (4, 16, 32):
            with self.subTest(roles=count), Monty(max_processes=count) as pool, ExitStack() as stack:
                roles = [
                    Role(stack.enter_context(pool.checkout(os_policy=POLICY, limits=LIMITS)))
                    for _ in range(count)
                ]
                for i, role in enumerate(roles):
                    view = np.zeros((3, 11, 11), dtype=int)
                    view[0, 0, 0] = i % 2
                    self.assertEqual(role.evaluate({'source': source, 'view': view.tolist()}), 0)
                common = np.zeros((3, 11, 11), dtype=int).tolist()
                for i, role in enumerate(roles):
                    self.assertEqual(role.evaluate({'view': common}), i % 2)


if __name__ == '__main__':
    unittest.main()
