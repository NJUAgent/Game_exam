"""Offline tests use pinned converters and scorers. No LCU, game or model."""
import importlib
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT / 'game_first_exam'
NATIVE = GAME / 'benchmarks/lolplay'
SOURCE = Path(os.environ.get('LOLPLAY_SOURCE', ROOT.parent / 'upstream/source'))
sys.path[:0] = list(map(str, [NATIVE, GAME / 'runtime', GAME / 'runtime/external',
                             ROOT / 'shared/connection', SOURCE]))

from adapter import Adapter
from external_client import GameClient
from external_grade import grade
from external_server import Live, HTTPServer, Handler
from host import serve
from instance_schema import HOST_HASHES, profile, validate
from metric_rules import compact, metrics
from windows_backend import converter, preflight, validate_action


def task(i):
    return getattr(importlib.import_module(f'task.task_{i:03}'), f'Task{i:03}')()


class Fixture:
    def __init__(self, i=1, delta=0):
        self.task = task(i)
        self.computer = converter(SOURCE)
        self.commands = []
        self.delta = delta
        self.evaluate = self.task.evaluate
        object.__setattr__(self.task, 'evaluate', lambda: self.evaluate(self))

    def get_live_data(self):
        return dict(activePlayer=dict(championStats=dict(maxHealth=2000 + self.delta)),
                    allPlayers=[dict(rawChampionName='game_character_displayname_' +
                                      self.task.evaluator['champion'], scores=dict(creepScore=30 + self.delta))],
                    gameData=dict(gameTime=601, gameMode='CLASSIC', mapNumber=11))

    def setup(self):
        self.task._task_started_at = time.monotonic() - 601
        self.task._task_start_game_time = 1

    def bind(self):
        pass

    def screen(self):
        return 200, 100

    def capture(self, value=None):
        if value is not None:
            self.commands.append(self.computer.action_to_code(value))
        return 'iVBORw0KGgo='

    def close(self):
        pass


class Tests(unittest.TestCase):
    def test_task_catalog_and_pins(self):
        import hashlib
        manifest = json.loads((NATIVE / 'SOURCE.json').read_text())
        for path, digest in HOST_HASHES.items():
            self.assertEqual(hashlib.sha256((NATIVE / path).read_bytes()).hexdigest(), digest)
        for path, digest in manifest['runtime_sha256'].items():
            self.assertEqual(hashlib.sha256((SOURCE / path).read_bytes()).hexdigest(), digest)
        self.assertEqual([task(i).id for i in range(1,37)], [f'task_{i:03}' for i in range(1,37)])
        with patch.object(sys, 'platform', 'linux'), self.assertRaises(RuntimeError):
            preflight(SOURCE)

    def test_closed_schema(self):
        for change in [dict(seed=1), dict(task_id=True), dict(backend='override'),
                       dict(metric_spec={'reducer':'typo'}), dict(duration_s=1), dict(capture_at_deadline=True)]:
            with self.assertRaises(ValueError):
                validate({**profile(1), **change})

    def test_inputs(self):
        c = converter(SOURCE)
        for v in ['import os', {'action_type':'TYPING','text':'hello'},
                  {'action_type':'KEY_DOWN','key':'ctrl'}, {'action_type':'MOVE_TO','x':200,'y':0},
                  {'action_type':'HOTKEY','keys':['altleft','f4']}, {'action_type':'CLICK','x':True,'y':0},
                  {'action_type':'PRESS','key':'q','duration':2}, {'action_type':'PRESS','key':'win'}]:
            with self.assertRaises(ValueError):
                validate_action(c,v,(200,100))
        for v in [{'action_type':'HOTKEY','keys':['ctrl','q']},
                  {'action_type':'RIGHT_CLICK','parameters':{'x':199,'y':99}}]:
            self.assertEqual(validate_action(c,v,(200,100)),v['action_type'])

    def test_native_thresholds(self):
        for i in (1,4):
            for delta in (-1,0):
                f = Fixture(i,delta)
                f.setup()
                native = metrics(compact(f.task.evaluate()),profile(i))
                self.assertEqual(native['native_score'], int(delta == 0))
                with self.assertRaises(ValueError):
                    metrics(compact(f.evaluate(type('Empty', (), {'get_live_data': lambda self: {}})())),profile(i))

    def test_deadline_without_polling(self):
        f = Fixture(4)
        adapter = Adapter(profile(4), f)
        self.addCleanup(adapter.close)
        with patch('adapter.threading.Timer') as timer:
            adapter.observe()
            adapter.step('DONE')
            self.assertIsNone(adapter.result)
            timer.assert_called_once_with(600, adapter.evaluate)
            timer.call_args.args[1]()
            self.assertTrue(adapter.finish()['evaluation']['success'])
            with self.assertRaises(ValueError):
                adapter.step('WAIT')

    def live(self, fixture):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        sock = socket.socket(socket.AF_UNIX)
        self.addCleanup(sock.close)
        path = Path(tmp.name) / 'game.sock'
        sock.bind(str(path))
        sock.listen()
        adapter = Adapter(profile(1), fixture)
        self.addCleanup(adapter.close)
        def run():
            conn, _ = sock.accept()
            with conn, conn.makefile('rb') as reader, conn.makefile('wb') as writer:
                serve(adapter,reader,writer)
        threading.Thread(target=run,daemon=True).start()
        live = Live(profile(1), Path(tmp.name), path, 1200)
        self.addCleanup(live.sock.close)
        self.addCleanup(live.stream.close)
        return live

    def test_http_to_native_and_grade(self):
        fixture = Fixture()
        live = self.live(fixture)
        with HTTPServer(('127.0.0.1',0),Handler) as http:
            http.live = live
            thread = threading.Thread(target=http.serve_forever,daemon=True)
            thread.start()
            try:
                c = GameClient('http://127.0.0.1:' + str(http.server_port),request_timeout=3)
                self.assertFalse(c.status()['running'])
                obs = c.observe()
                self.assertEqual(set(obs['observation']),{'image_png_base64'})
                self.assertLess(c.observe()['time_left_s'],obs['time_left_s'])
                with self.assertRaises(ValueError):
                    c.step('python',0)
                action = {'action_type':'PRESS','key':'space'}
                result = c.step(action,0,'x')
                self.assertEqual(c.step(action,0,'x'), result)
                self.assertEqual(len(fixture.commands),1)
                for step,rid in ((0,'y'),(1,'x')):
                    with self.assertRaises(ValueError):
                        c.step('WAIT',step,rid)
                self.assertTrue(c.step('FAIL',1)['done'])
                final=live.seal()
                self.assertEqual(grade(final,profile(1))['primary_score'],1)
                for change in (dict(instance_sha256='x'),dict(success=False),dict(steps=101),dict(metrics={})):
                    with self.assertRaises(ValueError):
                        grade({**final,**change},profile(1))
            finally:
                http.shutdown()
                thread.join()

    def test_disconnect_invalidates(self):
        live = self.live(Fixture())
        live.sock.shutdown(socket.SHUT_RDWR)
        self.assertFalse(live.seal()['result_valid'])

    def test_action_error_is_a_fault(self):
        from adapter import RejectedInput
        f = Fixture()
        adapter = Adapter(profile(1), f)
        self.addCleanup(adapter.close)
        adapter.observe()
        with patch.object(f, 'capture', side_effect=ValueError('desktop error')):
            with self.assertRaises(ValueError) as got:
                adapter.step('WAIT')
            self.assertNotIsInstance(got.exception, RejectedInput)


if __name__ == '__main__':
    unittest.main()
