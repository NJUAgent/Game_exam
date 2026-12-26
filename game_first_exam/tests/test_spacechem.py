"""Native, public session and isolated evidence regressions."""
import base64
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p) for p in ('scripts', 'game_first_exam/runtime', 'game_first_exam/benchmarks/spacechem')]
from adapter import Adapter
from game_schemas import load_schema
from grade import grade
from metric_rules import validate_metrics
from scoring import scores, frontier
from server import Game, InvalidAction
from simulation import simulate
import schem

TASKS = ROOT / 'game_first_exam/tasks/spacechem'
load_schema('spacechem')


def submit(game, text):
    raw = text.encode()
    for i in range(0, len(raw), 1800):
        action = ('append:' if i else 'begin:') + base64.b64encode(raw[i:i+1800]).decode()
        send(game, action)
    send(game, 'run:' + hashlib.sha256(raw).hexdigest())


def send(game, action):
    body = dict(request_id=f'action-{game.steps:08}', expected_step=game.steps, action=action)
    assert len(json.dumps(body)) < 4096
    result = game.submit(body)
    assert result == game.submit(body)


class TestSpaceChem(unittest.TestCase):
    def test_grading(self):
        self.assertEqual(frontier([(1, 2, 3), (2, 2, 3), (1, 2, 3)]), [(1, 2, 3)])
        s = scores([(414, 0, 0)], [(407, 0, 0)])
        self.assertAlmostEqual(s['record_proximity'], 99.4364, places=4)
        self.assertAlmostEqual(s['hypervolume_3d'], 98.28009828)
        ref = [(45, 1, 14), (115, 1, 6)]
        s = scores([(51, 1, 11), (52, 1, 10)], ref)
        self.assertAlmostEqual(s['record_proximity'], 82.745098039)
        self.assertAlmostEqual(s['sum_score'], 100*60/63)
        self.assertEqual(s['new_frontier_points'], 2)

    def test_each_frozen_oracle(self):
        for task in sorted(TASKS.glob('*-standard')):
            with self.subTest(task=task.name), tempfile.TemporaryDirectory() as tmp:
                cfg = json.loads((task/'tests/instance.json').read_text())
                game = Game.open(Adapter, cfg, task, tmp, cfg['seconds'])
                self.assertIsNone(game.final, game.final)
                self.assertNotIn('archive', game.spec())
                self.assertNotIn('random-seed', json.dumps(game.spec()))
                fp = game.adapter.fingerprint()
                game.observe()
                self.assertEqual(fp, game.adapter.fingerprint())
                with self.assertRaises(InvalidAction):
                    send(game, 'reset')
                for design in sorted((task/'solution').glob('design*.txt')):
                    text = design.read_text()
                    submit(game, text)
                    last = game.observe()['observation']['last']
                    self.assertEqual(last['status'], 'solved', last)
                    native = schem.Solution(text).run(max_cycles=25000000)
                    self.assertEqual(list(native), last['score'])
                game.finalize('agent_finished')
                result = grade(game.final, cfg, validate_metrics)
                self.assertGreater(result['primary_score'], 0)
                self.assertEqual(result['success'], 1)
                changed = copy.deepcopy(game.final)
                changed['metrics']['designs'][0]['score'][0] += 1
                with self.assertRaises(ValueError):
                    validate_metrics(changed, cfg)
                game.close()

    def test_cutoff_retains_completed_design_and_rejects_late_requests(self):
        task = next(TASKS.glob('spacechem-research-tutorial-1-*'))
        cfg = json.loads((task/'tests/instance.json').read_text())
        with tempfile.TemporaryDirectory() as tmp:
            game = Game.open(Adapter, cfg, task, tmp, cfg['seconds'])
            self.addCleanup(game.close)
            submit(game, (task/'solution/design0.txt').read_text())
            retained = game.adapter.metrics()
            previous = game.reward
            stop = game.started + cfg['seconds']
            with patch('server.time.monotonic', return_value=stop - .001):
                self.assertFalse(game.observe()['done'])
            for timestamp in (stop, stop + .001):
                with patch('server.time.monotonic', return_value=timestamp):
                    self.assertTrue(game.observe()['done'])
                    self.assertEqual(game.final['reason'], 'time_limit')
                    self.assertEqual(game.final['metrics'], retained)
                    verdict = grade(game.final, cfg, validate_metrics)
                    self.assertGreater(previous, 0)
                    self.assertEqual(verdict['primary_score'], previous)
                    with self.assertRaises(ValueError):
                        send(game, 'run:'+'0'*64)

    def test_bad_input_and_budget(self):
        task = next(TASKS.glob('spacechem-research-tutorial-1-*'))
        cfg = json.loads((task/'tests/instance.json').read_text())
        text = (task/'solution/design0.txt').read_text()
        for bad in [text.replace(cfg['env_id'], 'Other'), text+'\n'+text, 'SOLUTION:bad', '']:
            self.assertEqual(simulate(cfg['env_id'], bad)['status'], 'invalid')
        self.assertEqual(simulate(cfg['env_id'], text.replace('0-0-0','1-1-1'))['score'], [51, 1, 11])
        with tempfile.TemporaryDirectory() as tmp:
            game = Game.open(Adapter, cfg, task, tmp)
            submit(game, 'bad format')
            send(game, 'run:'+'0'*64)
            self.assertFalse(game.adapter.success())
            game.started -= 601
            self.assertTrue(game.observe()['done'])
            self.assertEqual(grade(game.final, cfg, validate_metrics)['primary_score'], 0)
            game.close()


if __name__ == '__main__':
    unittest.main()
