"""New execution modes replay the same frozen native environments as their standard twins."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
BENCH=os.environ['GAME_TEST_BENCHMARK']
sys.path[:0]=[str(ROOT/'game_first_exam/runtime/modes'),str(ROOT/'game_first_exam/runtime'),str(ROOT/'scripts'),str(ROOT/'game_first_exam/benchmarks'/BENCH)]
from game_schemas import register_schemas
register_schemas()
from adapter import Adapter
from metric_rules import validate_metrics
from mode_grade import replay
from server import Game
from realtime_server import Realtime

class NativeModes(unittest.TestCase):
    @unittest.skipUnless(BENCH == 'minihack', 'MiniHack privileged only')
    def test_privileged_replay_boundaries(self):
        from privileged import Session
        task = ROOT / 'game_first_exam/tasks/minihack/minihack-room-i01-privileged'
        session = Session(task / 'tests/instance.json', task / 'environment/sim')
        self.addCleanup(session.close)
        initial = session.status()
        self.assertEqual(initial, {'success': False, 'sim_steps': 0, 'resets': 1,
                                   'state_sha': session.instance['initial_state_sha256']})
        self.assertEqual(session.status(), initial)
        session.step('E')
        current = session.status()
        self.assertEqual(current['sim_steps'], 1)
        self.assertEqual(current['resets'], 1)
        self.assertEqual(session.replay(session.actions), {**current, 'resets': 2})
        for bad in ('SE', ['E', 'bad'], [1], [None], ['N'] * 101):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                session.replay(bad)
            self.assertEqual(session.status(), {**current, 'resets': 2})
        self.assertEqual(session.replay([]), {**initial, 'resets': 3})
        plan = json.loads((task / 'solution/actions.json').read_text())
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'actions.json'
            session.step('E')
            session.save(path)
            before = path.read_bytes()
            result = session.replay(plan)
            self.assertTrue(result['success'])
            self.assertEqual(result['sim_steps'], len(plan))
            self.assertEqual(result['resets'], 4)
            self.assertEqual(session.status(), result)
            self.assertTrue(session.observe()['done'])
            with self.assertRaises(ValueError):
                session.step('N')
            with self.assertRaisesRegex(ValueError, 'after episode end'):
                session.replay(plan + ['N'])
            self.assertFalse(session.status()['success'])
            self.assertEqual(session.actions, [])
            self.assertEqual(path.read_bytes(), before)
        # Blocked moves count. On the last move NLE reports ABORTED
        # even when that move reaches the staircase.
        limit = session.instance['native_max_steps']
        for count, success in [(limit - 1, True), (limit, False)]:
            result = session.replay(['NW'] * (count - len(plan)) + plan)
            self.assertEqual(result['sim_steps'], count)
            self.assertEqual(result['success'], success)
            self.assertTrue(session.done)
            status = session.env.unwrapped.StepStatus
            self.assertEqual(session.adapter.info['end_status'],
                             status.TASK_SUCCESSFUL if success else status.ABORTED)

    def test_native_mode(self):
        if BENCH=='minihack':
            from privileged import Session
            task=ROOT/'game_first_exam/tasks/minihack/minihack-room-i01-privileged'
            instance_path=task/'tests/instance.json'
            session=Session(instance_path,task/'environment/sim')
            try:
                initial=session.adapter.fingerprint()
                self.assertEqual(len(session.observe()['observation']['chars']),21)
                self.assertEqual(set(session.spec()['observation_fields']),set(session.observe()['observation']))
                self.assertEqual(session.spec()['observation_profile'],'native-full-observation-v1')
                session.step('SE');session.reset()
                self.assertEqual(session.actions,[]);self.assertEqual(initial,session.adapter.fingerprint())
                for action in json.loads((task/'solution/actions.json').read_text()):session.step(action)
                direct = session.status()
                self.assertTrue(direct['success'])
                self.assertEqual(session.replay(session.actions), {**direct, 'resets': direct['resets'] + 1})
                with tempfile.TemporaryDirectory() as tmp:
                    path=Path(tmp)/'actions.json';session.save(path)
                    # Poison the agent's local state after exporting: the verifier must ignore it.
                    session.adapter.total_return=-999
                    result=replay(json.loads(instance_path.read_text()),json.loads((task/'tests/mode.json').read_text()),path,Path(tmp)/'verifier',Adapter,validate_metrics)
                    self.assertEqual(result['primary_score'],100);self.assertEqual(result['graded_by_live'],0)
                    self.assertTrue((Path(tmp)/'verifier/replay.mp4').is_file())
                    submitted = json.loads(path.read_text())
                    submitted['actions'].append('N')
                    path.write_text(json.dumps(submitted))
                    rejected = replay(json.loads(instance_path.read_text()), json.loads((task/'tests/mode.json').read_text()),
                                      path, Path(tmp)/'rejected', Adapter, validate_metrics)
                    self.assertEqual(rejected['reason'], 'bad_trajectory')
                    self.assertEqual(rejected['native_metrics'], {'success': 0, 'completion_score': 0})
                    self.assertEqual(rejected['primary_score'], 0)
                    self.assertEqual(json.loads((Path(tmp)/'rejected/final.json').read_text())['metrics']['completion_score'], 100)
            finally:session.close()
        else:
            task=ROOT/'game_first_exam/tasks/crafter/crafter-survival-i01-realtime'
            instance=json.loads((task/'tests/instance.json').read_text());mode=json.loads((task/'tests/mode.json').read_text())
            with tempfile.TemporaryDirectory() as tmp:
                rt=Realtime(Game.open(Adapter,instance,task/'environment/sim',tmp),mode)
                try:
                    actions=json.loads((task/'solution/actions.json').read_text())
                    rt.submit({'actions':actions,'at':None,'request_id':'reference'})
                    for _ in actions:rt.tick(rt.next_tick)
                    self.assertTrue(rt.game.adapter.success());self.assertEqual(rt.game.steps,len(actions))
                    rt.tick(rt.next_tick)
                    self.assertEqual(rt.held_steps,1)
                finally:rt.seal()

if __name__=='__main__':unittest.main()
