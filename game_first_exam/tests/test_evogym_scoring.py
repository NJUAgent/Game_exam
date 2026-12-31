"""Check EvoGym event detection and independent grading at the objective boundaries."""
from collections import deque
import json
from pathlib import Path
import sys
import unittest

GAME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GAME / 'runtime'))
sys.path.insert(0, str(GAME))
from benchmarks.evogym.adapter import Adapter
from benchmarks.evogym.instance_schema import validate
from benchmarks.evogym.metric_rules import validate_metrics


class EvoGymScoring(unittest.TestCase):
    def start(self, mode):
        name = 'platformjumper' if mode == 'platform' else mode
        path = next((GAME / 'tasks/evogym').glob(f'evogym-{name}-*/tests/instance.json'))
        self.instance = i = json.loads(path.read_text())
        validate(i)
        # Feed synthetic vertex extrema through the same progress and metrics code as a native step.
        self.robot = a = Adapter.__new__(Adapter)
        a.mode = mode
        a.max_steps = i['native_max_steps']
        a.action_dim = {'platform': 7, 'climber': 25, 'catcher': 12}[mode]
        a.target_x, a.target_height = i['target_x'], i['target_height']
        a.min_height, a.hold_steps = i['min_height'], i['hold_steps']
        a.support_window = deque(maxlen=a.hold_steps)
        a.steps = a.hold_streak = a.best_hold_streak = 0
        a.total_reward = 0.0
        a.max_com_x, a.max_com_y = (0.25, 0.75) if mode == 'platform' else (0.35, 0.35)
        if mode == 'catcher':
            a.max_com_x, a.max_com_y = 2.5, 0.355
            a.catch_samples = []
            a.in_position = a.dropped = False
        a.min_com_y = a.max_com_y
        a.package_com = a.package_y = a.crossing = None
        a.native_done = a.native_terminated = a.native_truncated = a.descended = False

    def sample(self, x, y, left, right, bottom, count=1):
        a = self.robot
        a._com = lambda name: (x, y)
        a._bounds = lambda: (left, right, bottom)
        for _ in range(count):
            a.steps += 1
            a._update_progress()
            a.success_flag = a._success_condition() and not a.native_terminated

    def check(self, expected):
        a = self.robot
        m = a.metrics()
        self.assertEqual(m['completion_score'], expected)
        reason = ('native_terminated' if a.native_terminated else
                  'native_truncated' if a.native_truncated else
                  'policy_stop' if a.success() else
                  'step_limit' if a.steps == a.max_steps else 'agent_finished')
        final = dict(metrics=m, steps=a.steps, success=a.success(), truncated=a.native_truncated,
                     terminated=a.native_terminated, reason=reason)
        final['return'] = a.total_reward
        validate_metrics(final, self.instance)
        return final

    def catch(self, count=1, *, x=2.70, px=2.8, py=0.52, bottom=0.40, tilt=0.0):
        a = self.robot
        a._com = lambda name: (x, 0.35) if name == 'robot' else (px, py)
        a._tray = lambda: [[x - 0.2, 0.4], [x + 0.2, 0.4 + tilt]]
        a._package_bottom = lambda: bottom
        for _ in range(count):
            a.steps += 1
            a._update_progress()
            a.success_flag = a._success_condition() and not a.native_terminated

    def test_last_step_and_native_flags(self):
        from unittest.mock import Mock

        for failure, cutoff, landed, reason in (
                (False, False, True, 'policy_stop'),
                (False, False, False, 'step_limit'),
                (False, True, True, 'native_truncated'),
                (False, True, False, 'native_truncated'),
                (True, False, True, 'native_terminated'),
                (True, True, True, 'native_terminated')):
            with self.subTest(failure=failure, cutoff=cutoff, landed=landed):
                self.start('climber')
                a = self.robot
                self.sample(0.35, 1.3, 0.10, 0.60, 0.95, 29)
                a.steps = a.max_steps - 1
                a.ended = False
                a.env = Mock()
                a.env.step.return_value = ([], 0.1, failure, cutoff, {})
                if not landed:
                    a._bounds = lambda: (0.10, 0.60, 0.94)
                result = a.step(' '.join(['1'] * a.action_dim))
                self.assertEqual((result.terminated, result.truncated), (failure, cutoff))
                self.assertEqual(result.policy_stop, reason == 'policy_stop')
                self.assertTrue(a.ended)
                final = self.check(100 if landed and not failure else 0)
                self.assertEqual(final['reason'], reason)
                with self.assertRaises(ValueError):
                    validate_metrics(dict(final, reason='time_limit'), self.instance)
                final['metrics']['native_done'] = not a.native_done
                with self.assertRaises(ValueError):
                    validate_metrics(final, self.instance)

    def test_frozen_stop_policy(self):
        self.start('catcher')
        for changed in (dict(max_steps=None), dict(early_stop_policy='other')):
            with self.assertRaises(ValueError):
                validate({**self.instance, **changed})

    def test_bad_targets_are_rejected_before_stepping(self):
        self.start('platform')
        for action in ['1.0', '1 ' * 6 + '1.61', '1 ' * 6 + 'nan']:
            self.assertFalse(self.robot.is_legal_action(action))
        self.assertTrue(self.robot.is_legal_action('0.6 1 1 1 1 1 1.6'))
        self.assertEqual(self.robot.steps, 0)

    def test_catcher_must_approach_before_impact(self):
        self.start('catcher')
        self.catch(x=2.8, py=1.0, bottom=0.85)
        self.assertFalse(self.robot.descended)
        self.catch(x=2.69, py=0.99, bottom=0.84)
        self.catch(60)
        self.assertFalse(self.robot.in_position)
        self.check(0)

    def test_catcher_support_is_consecutive_and_verified(self):
        for miss in [dict(px=3.01), dict(py=0.49), dict(bottom=0.42), dict(tilt=0.03)]:
            with self.subTest(miss=miss):
                self.start('catcher')
                self.catch(49)
                self.check(0)
                self.catch(**miss)
                self.assertEqual(self.robot.hold_streak, 0)
                self.catch(49)
                self.check(0)
                self.catch()
                final = self.check(100)
                final['metrics']['catch_samples'][-2][3] = 0.45
                with self.assertRaises(ValueError):
                    validate_metrics(final, self.instance)

    def test_catcher_drop_and_native_failure(self):
        self.start('catcher')
        self.catch(49)
        self.catch(py=0.24, bottom=0.12)
        self.catch(60)
        self.check(0)
        self.start('catcher')
        self.robot.native_done = self.robot.native_terminated = True
        self.catch(50)
        final = self.check(0)
        final['metrics'].pop('catch_samples')
        with self.assertRaises(ValueError):
            validate_metrics(final, self.instance)

    def test_walking_or_skipping_the_gap_is_insufficient(self):
        self.start('platform')
        self.sample(0.61, 0.75, 0.46, 0.76, 0.60)
        self.check(0)
        self.sample(2.05, 0.95, 1.9, 2.2, 0.81)
        self.sample(2.4, 0.95, 2.25, 2.55, 0.80, 20)
        self.check(0)

    def test_crossing_requires_full_landing_and_evidence(self):
        self.start('platform')
        self.sample(2.05, 1.1, 1.9, 2.2, 0.95)
        self.sample(2.4, 0.95, 2.25, 2.55, 0.80, 19)
        self.check(0)
        self.sample(2.4, 0.99, 2.25, 2.55, 0.84)
        self.assertEqual(self.robot.hold_streak, 0)
        self.sample(2.35, 0.95, 2.20, 2.50, 0.80, 20)
        final = self.check(100)
        final['metrics'].pop('crossing')
        with self.assertRaises(ValueError):
            validate_metrics(final, self.instance)

    def test_native_failure_or_fall_overrides_landing(self):
        for failed in (True, False):
            self.start('platform')
            if not failed:
                self.sample(1.7, 0.39, 1.6, 1.8, 0.24)
            self.sample(2.05, 1.1, 1.9, 2.2, 0.95)
            self.robot.native_done = self.robot.native_terminated = failed
            self.sample(2.4, 0.95, 2.25, 2.55, 0.80, 20)
            self.check(0)

    def test_climbing_requires_height_clearance_and_both_walls(self):
        self.start('climber')
        for sample in [(0.35, 0.38, 0.10, 0.60, 0.10), (0.35, 1.3, 0.10, 0.60, 0.94),
                       (0.35, 1.3, 0.11, 0.60, 1.0), (0.35, 1.3, 0.10, 0.59, 1.0)]:
            self.sample(0.35, 1.3, 0.105, 0.595, 0.95, 29)
            self.check(0)
            self.sample(*sample)
            self.assertEqual(self.robot.hold_streak, 0)
        self.sample(0.35, 1.3, 0.105, 0.595, 0.95, 30)
        self.check(100)

    def test_grader_rejects_changed_or_missing_support_samples(self):
        self.start('climber')
        self.sample(0.35, 1.3, 0.10, 0.60, 1.0, 30)
        for value in (0.11, float('nan')):
            final = self.check(100)
            final['metrics']['support_window'][1] = [0.35, 1.3, value, 0.60, 1.0]
            with self.assertRaises(ValueError):
                validate_metrics(final, self.instance)
        final = self.check(100)
        final['metrics']['support_window'].pop()
        with self.assertRaises(ValueError):
            validate_metrics(final, self.instance)


if __name__ == '__main__':
    unittest.main()
