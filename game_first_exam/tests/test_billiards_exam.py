"""Check upstream reference trajectories in the simulator image.

Run with the task sim image, BILLIARDS_RECORD empty, PYTHONPATH=/srv, and the
project mounted at /repo. No network is used at runtime.
"""
import ast
import copy
import json
import re
import unittest
from pathlib import Path

from adapter import Adapter, PATTERN
from config_schema import validate_instance
from metric_rules import score, validate_metrics

TASKS = Path('/repo/game_first_exam/tasks/billiards')


class BilliardsExam(unittest.TestCase):
    def test_action_bounds(self):
        self.assertIsNotNone(re.fullmatch(PATTERN, 'shoot 06283185 5240000 +450001 -450001 1256637'))
        for bad in ('shoot 06283186 5240000 +000000 +000000 0000000',
                    'shoot 00000000 0000000 +000000 +000000 0000000',
                    'shoot 00000000 0000001 +450002 +000000 0000000',
                    'shoot 00000000 0000001 +000000 +000000 1256638'):
            self.assertIsNone(re.fullmatch(PATTERN, bad), bad)

    def test_scoring_boundaries(self):
        layout = dict(paper='snooker', zones=[dict(ids=[0], x=0, y=0, rx=1, ry=1)], no_pot=False)
        shot = dict(balls=[dict(id=0, x=1, y=0)], events=[dict(type='Pot', a=i) for i in (0, 1, 7)])
        result = score(layout, shot)
        self.assertEqual((result['raw_points'], result['max_points'], result['exam_fraction']), (7, 4, 1))
        layout['no_pot'] = True
        self.assertEqual(score(layout, shot)['raw_points'], 1)
        self.assertEqual(score(layout, None)['exam_fraction'], 0)

    def test_invalid_evidence(self):
        path = TASKS / 'billiards-sagu-q01-i01-standard/tests/instance.json'
        instance = validate_instance(json.loads(path.read_text()))
        adapter = Adapter(instance)
        try:
            adapter.step('shoot 00000000 1000000 +000000 +000000 0000000')
            metrics = adapter.metrics()
        finally:
            adapter.close()
        final = {'steps': 1, 'terminated': True, 'truncated': False, 'metrics': metrics,
                 'success': metrics['full_points'], 'return': metrics['exam_fraction']}
        validate_metrics(final, instance)
        for field, value in [('balls', {'x': float('nan')}), ('balls', {'on_table': 1}),
                             ('events', {'type': 'Pot'}), ('events', {'time_ms': -1}),
                             ('events', {'a': 4}), ('events', {'value': float('inf')})]:
            with self.subTest(field=field, value=value):
                broken = copy.deepcopy(final)
                broken['metrics']['shot'][field][0].update(value)
                with self.assertRaises(ValueError):
                    validate_metrics(broken, instance)
        metrics['raw_points'] += 1
        with self.assertRaises(ValueError):
            validate_metrics(final, instance)

    def test_reference_shots_and_initial_hashes(self):
        paths = sorted(TASKS.glob('*/tests/instance.json'))
        self.assertEqual(len(paths), 66)
        partial = {'threecushion-q12': 0, 'threecushion-q16': 1}
        for path in paths:
            instance = validate_instance(json.loads(path.read_text()))
            with self.subTest(task=instance['env_id']):
                oracle = (path.parents[1] / 'solution/solve.sh').read_text()
                payload = re.search(r'game\.step\((.+?), expected_step=', oracle)[1]
                engine = Adapter(instance)
                try:
                    self.assertEqual(engine.fingerprint(), instance['initial_state_sha256'])
                    self.assertEqual(engine.observe(), engine.observe())
                    transition = engine.step(ast.literal_eval(payload))
                    self.assertTrue(transition.terminated)
                    metrics = engine.metrics()
                    self.assertEqual(metrics['raw_points'],
                                     partial.get(instance['env_id'], metrics['max_points']))
                    validate_metrics({'steps': 1, 'terminated': transition.terminated,
                                      'truncated': transition.truncated, 'metrics': metrics,
                                      'return': transition.reward, 'success': engine.success()}, instance)
                finally:
                    engine.close()


if __name__ == '__main__':
    unittest.main()
