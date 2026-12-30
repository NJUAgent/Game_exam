"""Scoring regression tests independent of the game installation."""
import hashlib
import json
import tempfile
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'game_first_exam/runtime'))
from game_first_exam.benchmarks.pokerl.adapter import Adapter
from game_first_exam.benchmarks.pokerl.metric_rules import validate_metrics, validate_trace


class Scoring(unittest.TestCase):
    def test_verifier_binds_actions_to_final(self):
        row = [1, 'a', 1.0, 'state']
        digest = hashlib.sha256(json.dumps(row).encode()).hexdigest()
        final = dict(instance_sha256='instance', steps=1, invalid_actions=0,
                     metrics={'trace_sha256': digest}, **{'return': 1.0})
        events = [dict(event='start', instance_sha256='instance'),
                  dict(event='step', step=1, request_id='x', action='a', reward=1.0,
                       state_sha256='state'), dict(event='final', **final)]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'episode.jsonl'
            with self.assertRaises(FileNotFoundError):
                validate_trace(final, path)
            path.write_text('\n'.join(map(json.dumps, events)))
            validate_trace(final, path)
            for modified in (events[:-1], [events[0], dict(events[1], action='b'), events[2]],
                             [*events, events[2]]):
                path.write_text('\n'.join(map(json.dumps, modified)))
                with self.assertRaises(ValueError):
                    validate_trace(final, path)

    def test_current_hp_in_party_order(self):
        for hp in (0, 4, 9, 257, 258):
            memory = SimpleNamespace(get_party_count=lambda: 1,
                                     read_byte=lambda address: hp.to_bytes(2, 'big')[address - 0xD16C])
            self.assertEqual(Adapter._party_alive(memory), hp > 0)
            self.assertEqual(Adapter._party_hp_bytes(memory, 0), hp.to_bytes(2, 'big'))

    def test_rival_requires_a_completed_victory(self):
        m = dict(success=1, completion_score=100, native_steps=20, native_max_steps=3000,
                 native_return=0, native_done=True, battle_seen=True, in_battle=False,
                 rival_battle_seen=True, rival_battle_won=True, battle_hp_at_end=14, battle_hp_bytes='000e', map_id=40)
        f = dict(success=True, metrics=m, steps=20, terminated=True, truncated=False,
                 **{'return': 0})
        instance = dict(family='rival-battle', max_steps=1000, native_max_steps=3000)
        validate_metrics(f, instance)
        for key, value in [('battle_hp_at_end', 0), ('battle_hp_at_end', 3584), ('in_battle', True), ('map_id', 38),
                           ('rival_battle_seen', False), ('rival_battle_won', False)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_metrics(dict(f, metrics={**m, key: value}), instance)

    def test_final_step_can_win_without_inventing_native_termination(self):
        a = Adapter.__new__(Adapter)
        a.trace = hashlib.sha256()
        a.fingerprint = lambda: 'test'
        a.family, a.steps, a.run_steps = 'rival-battle', 999, 999
        a.ended = a.battle_ended = a.rival_battle_won = False
        a.max_steps = a.per_run_steps = 1000
        a.runs, a.run_index = 1, 0
        a.total_reward, a.run_results, a.starter = 0.0, [], None
        a.env = SimpleNamespace(step=lambda action: (None, 2, False, False, {}))
        a._update_story = lambda: setattr(a, 'rival_battle_won', True)
        move = a.step('a')
        self.assertEqual(a.steps, a.max_steps)
        self.assertTrue(a.success() and move.policy_stop)
        self.assertFalse(move.terminated or move.truncated)
        self.assertEqual(move.reward, 2)

    def test_blackout_ends_route(self):
        a = Adapter.__new__(Adapter)
        a.trace = hashlib.sha256()
        a.fingerprint = lambda: 'test'
        a.family, a.start_map_id = 'reach-viridian', 0
        a.steps = a.run_steps = a.run_index = 0
        a.total_reward = a.run_reward = 0.0
        a.runs, a.per_run_steps = 1, 1500
        a.ended = a.party_alive = a.reached_viridian = a.story_complete = False
        a.visited_route1 = True
        a.run_results, a.starter = [], None
        a.env = SimpleNamespace(step=lambda action: (None, 0, False, False, {'map_id': 12}))
        a._update_story = lambda: None
        move = a.step('up')
        self.assertTrue(move.policy_stop)
        self.assertFalse(move.terminated or move.truncated)
        self.assertFalse(a.success())


if __name__ == '__main__':
    unittest.main()
