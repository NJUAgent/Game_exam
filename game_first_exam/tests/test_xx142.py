"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

import json
import subprocess
import sys
import tempfile
import unittest
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
import runpy
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
EXAM = ROOT / "game_first_exam"
TASKS = EXAM / "tasks/xx142"
sys.path[:0] = [str(EXAM / "benchmarks/xx142"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "xx142-echo-i01-standard"


def load(task):
    return json.loads((task / "tests/instance.json").read_text())


def play(task, script, output):
    config = load(task)
    game = Game.open(Adapter, config, None, output)
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.game = game
        worker = Thread(target=server.serve_forever, args=(0.02,))
        worker.start()
        try:
            client = GameClient(f"http://127.0.0.1:{server.server_port}", startup_timeout=3)
            with patch("game_client.GameClient", return_value=client):
                runpy.run_path(str(script), run_name="__main__")
        finally:
            server.shutdown()
            worker.join()
            game.close()
    return json.loads((output / "final.json").read_text())


sys.path.insert(0, str(EXAM / "tests/benchmarks/xx142"))
from progression import POINTS, progression


class ProgressionTests(unittest.TestCase):
    def report(self, mask):
        tasks, trials = {}, []
        for i, family in enumerate(POINTS):
            task = f"xx142-{family}-i01-standard"
            digest = (TASKS / task / "DIGEST").read_text().strip()
            tasks[task] = dict(benchmark="xx142", family=family, digest=digest)
            win = (mask >> i) & 1
            trials.append(dict(task=task, family=family, digest=digest, valid=True, success=win,
                               primary_metric="win", primary_score=win, native_metrics={"win": win}))
        return dict(tasks=tasks, trials=trials, agent="oracle", model=None, complete=True,
                    report_runner_version="test", report_code_sha256={})

    def test_progression(self):
        weights = [2, 4, 6, 8, 12, 16, 22, 30]
        self.assertEqual(list(POINTS.values()), weights)
        for mask in range(256):
            report = self.report(mask)
            report["trials"].reverse()
            result = progression([report])
            expected = sum(w for i, w in enumerate(weights) if mask & (1 << i))
            self.assertEqual(result["score"], expected)
            self.assertEqual(result["clear_rate"], bin(mask).count("1") / 8)

    def test_progression_rejects_bad_evidence(self):
        for key, value in (("valid", False), ("digest", "other"), ("success", 0), ("primary_score", 0.5)):
            report = self.report(255)
            report["trials"][0][key] = value
            with self.assertRaises(ValueError):
                progression([report])
        report = self.report(255)
        with self.assertRaises(ValueError):
            progression([report, report])
        del report["tasks"][report["trials"].pop()["task"]]
        with self.assertRaises(ValueError):
            progression([report])


class NativeTests(unittest.TestCase):
    def test_opening(self):
        config = load(CONTROL)
        game = Adapter(config)
        self.addCleanup(game.close)
        game.spec()
        game.observe()
        self.assertEqual(game.frame().shape[2], 3)
        self.assertEqual(game.fingerprint(), config["initial_state_sha256"])
        config["seed"] += 1
        with self.assertRaises(ValueError):
            validate_instance(config)

    def test_backspace_and_disappearing_ghost(self):
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        initial = game.fingerprint()
        with self.assertRaises(ValueError):
            game.step("UP")
        self.assertEqual(game.fingerprint(), initial)
        for _ in range(51):
            game.step("U")
        self.assertEqual(game.observe()["player"], [448, 481])
        self.assertTrue(game.observe()["doors"][0]["open"])
        game.step("back")
        self.assertEqual(game.observe()["tick"], 0)
        self.assertFalse(game.observe()["doors"][0]["open"])
        for _ in range(51):
            game.step("wait")
        observation = game.observe()
        self.assertTrue(observation["doors"][0]["open"])
        self.assertEqual(observation["ghosts"], [{"at": [448, 481], "ticks": 51, "active": True}])
        game.step("wait")
        self.assertFalse(game.observe()["doors"][0]["open"])
        self.assertFalse(game.observe()["ghosts"][0]["active"])
        self.assertEqual(game.observe()["player"], [448, 736])
        for count in range(4):
            game.step("back")
            for _ in range(count + 1):
                game.step("U")
        self.assertEqual([g["ticks"] for g in game.observe()["ghosts"]], [52, 1, 2, 3])

    def test_hidden_histories_and_read_only_state(self):
        left = Adapter(load(CONTROL))
        self.addCleanup(left.close)
        right = Adapter(load(CONTROL))
        self.addCleanup(right.close)
        for game, direction in [(left, "L"), (right, "R")]:
            game.step(direction)
            game.step("back")
        self.assertEqual(left.observe(), right.observe())
        self.assertNotEqual(left.fingerprint(), right.fingerprint())
        before = left.fingerprint()
        left.observe()["doors"].clear()
        left.metrics()["levels"].clear()
        left.frame()
        self.assertEqual(left.fingerprint(), before)
        left.step("wait")
        right.step("wait")
        self.assertEqual(left.observe()["ghosts"][0]["at"], [443, 736])
        self.assertEqual(right.observe()["ghosts"][0]["at"], [453, 736])

    def test_exit_on_final_tick_beats_both_limits(self):
        config = load(CONTROL)
        with tempfile.TemporaryDirectory() as directory, patch.object(Game, "record_frame"):
            game = Game.open(Adapter, config, None, Path(directory))
            try:
                # Two full, automatically recorded loops, followed by exit contact
                # on tick 260 of loop three and step 780 of the whole exam.
                actions = ["wait"] * 260 + ["U"] * 51 + ["wait"] * 209 + ["wait"] * 162 + ["U"] * 98
                for i, action in enumerate(actions):
                    reply = game.submit({"action": action, "expected_step": i, "request_id": str(i)})
                    self.assertEqual(reply["done"], i + 1 == config["max_steps"])
                self.assertEqual(game.final["reason"], "native_terminated")
                self.assertTrue(game.final["budget_exhausted"])
                self.assertEqual(grade(game.final, config, validate_metrics)["primary_score"], 1)
                record = game.final["metrics"]["levels"][0]
                self.assertEqual(record["rewinds"], [260, 260])
                for field, bad in [("contact", [448, 249]), ("rewinds", [260, 3]),
                                   ("level", 2), ("tick", 0), ("contact", [448, float("nan")])]:
                    with self.subTest(field=field), patch.dict(record, {field: bad}), self.assertRaises(ValueError):
                        grade(game.final, config, validate_metrics)
            finally:
                game.close()

    def test_native_collision_and_pressed_counter(self):
        # Hold native buttons directly, bypassing the driver, and compare
        # every tick during a diagonal slide followed by a ghost replay.
        source = """
          import {levels, Game, STATE_PLAY} from './native.mjs'
          const native = new Game([levels[0]])
          native.buttonDown('*')
          for (let i = 0; i < 25; i++) native.tick()
          native.buttonDown('up')
          native.buttonDown('right')
          for (let i = 0; i < 80; i++) {
            if (i === 50) native.buttonUp('right')
            native.tick()
          }
          native.buttonUp()
          native.buttonDown('back')
          for (let i = 0; i < 80; i++) native.tick()
          native.buttonUp()
          native.buttonDown('up')
          if (native.inspect().state !== STATE_PLAY) throw Error('Expected live loop')
          for (let t = 0; t < 86; t++) {
            native.tick()
            const {player: live, ghosts: [ghost], level} = native.inspect()
            const {doors, switches} = level.getLevel()
            console.log(JSON.stringify([[live.position.x, live.position.y], [ghost.position.x, ghost.position.y],
                                        !ghost.dead, doors[0].open, switches[0].pressed]))
          }
        """
        native = subprocess.check_output(["node", "--input-type=module", "-e", source],
                                         cwd=EXAM / "benchmarks/xx142", text=True)
        game = Adapter(load(CONTROL))
        self.addCleanup(game.close)
        for action in ["UR"] * 50 + ["U"] * 30 + ["back"]:
            game.step(action)
        for row in native.splitlines():
            game.step("U")
            state = game.observe()
            ghost = state["ghosts"][0]
            self.assertEqual([state["player"], ghost["at"], ghost["active"],
                              state["doors"][0]["open"], state["switches"][0]["pressed"]], json.loads(row))

    def test_expired_session_cannot_win(self):
        task = sorted(TASKS.glob("*-standard"))[-1]
        with tempfile.TemporaryDirectory() as directory:
            config = load(task)
            game = Game.open(Adapter, config, None, Path(directory), wall_clock=1)
            try:
                game.observe()
                game.started -= 2
                self.assertTrue(game.observe()["done"])
                self.assertEqual(game.final["reason"], "time_limit")
                verdict = grade(game.final, config, validate_metrics)
                self.assertTrue(verdict["result_valid"])
                self.assertEqual(verdict["primary_score"], 0)
            finally:
                game.close()

    def test_each_native_level_once(self):
        from metric_rules import LEVELS
        instances = [load(t) for t in TASKS.glob("*-standard")]
        self.assertCountEqual([LEVELS[d["family"]] for d in instances], [(i,) for i in range(8)])

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 8)
        cases.append((CONTROL, EXAM / "tests/benchmarks/xx142/loss.py", 0))
        for task, script, expected in cases:
            with self.subTest(task=task.name, score=expected), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                final = play(task, script, output)
                self.assertIn(final["reason"], ("native_terminated", "step_limit"), final.get("error"))
                result = grade(final, load(task), validate_metrics)
                self.assertEqual(result["primary_score"], expected)
                self.assertTrue(result["result_valid"])
                self.assertGreater((output / "replay.mp4").stat().st_size, 0)
                self.assertFalse(json.loads((output / "recording.json").read_text())["render_error"])
                final["metrics"]["win"] = 1 - expected
                with self.assertRaises(ValueError):
                    grade(final, load(task), validate_metrics)


if __name__ == "__main__":
    unittest.main()
