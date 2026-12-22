"""Scoring regression tests independent of the game installation."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'game_first_exam/runtime'))
from game_first_exam.benchmarks.pokerl.adapter import Adapter
from game_first_exam.benchmarks.pokerl.metric_rules import validate_metrics


class Scoring(unittest.TestCase):
    def test_rival_requires_a_completed_victory(self):
        m = dict(success=1, completion_score=100, native_steps=20, native_max_steps=500,
                 native_return=0, native_done=True, battle_seen=True, in_battle=False,
                 rival_battle_seen=True, rival_battle_won=True, battle_hp_at_end=14, map_id=40)
        f = dict(success=True, metrics=m, steps=20, terminated=True, truncated=False,
                 **{'return': 0})
        instance = dict(family='rival-battle', native_max_steps=500)
        validate_metrics(f, instance)
        for key, value in [('battle_hp_at_end', 0), ('in_battle', True), ('map_id', 38),
                           ('rival_battle_seen', False), ('rival_battle_won', False)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_metrics(dict(f, metrics={**m, key: value}), instance)

    def test_blackout_ends_route(self):
        a = Adapter.__new__(Adapter)
        a.family, a.start_map_id = 'reach-viridian', 0
        a.steps = a.run_steps = a.run_index = 0
        a.total_reward = a.run_reward = 0.0
        a.runs, a.per_run_steps = 1, 1500
        a.ended = a.party_alive = a.reached_viridian = a.story_complete = False
        a.visited_route1 = True
        a.run_results, a.starter = [], None
        a.env = SimpleNamespace(step=lambda action: (None, 0, False, False, {'map_id': 12}))
        a._update_story = lambda: None
        self.assertTrue(a.step('up').terminated)
        self.assertFalse(a.success())


if __name__ == '__main__':
    unittest.main()
