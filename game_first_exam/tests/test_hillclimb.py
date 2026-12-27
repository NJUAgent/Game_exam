"""Exercise the native engine, public HTTP protocol, recording and isolated grade."""

import json
import runpy
import sys
import tempfile
import unittest
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
from unittest.mock import patch

import imageio_ffmpeg
from hill_racing_env.envs import HillRacingEnv

ROOT = Path(__file__).resolve().parents[2]
EXAM = ROOT / "game_first_exam"
TASKS = EXAM / "tasks/hillclimb"
sys.path[:0] = [str(EXAM / "benchmarks/hillclimb"), str(EXAM / "runtime"), str(ROOT / "shared/connection")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler

register_instance_schema(instance_schema)
CONTROL = TASKS / "hillclimb-meadow-i01-standard"


def load(task):
    return json.loads((task / "tests/instance.json").read_text())


class RecordingClient(GameClient):
    """Keep the observations that actually crossed the HTTP boundary."""

    def __init__(self, url):
        super().__init__(url, startup_timeout=3)
        self.states = {}

    def request(self, path, body=None):
        reply = super().request(path, body)
        if path in ("/observe", "/submit"):
            self.states[reply["step"]] = reply
        return reply


def play(task, script, output):
    config = load(task)
    game = Game.open(Adapter, config, None, output)
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.game = game
        worker = Thread(target=server.serve_forever, args=(0.02,))
        worker.start()
        try:
            client = RecordingClient(f"http://127.0.0.1:{server.server_port}")
            with patch("game_client.GameClient", return_value=client):
                runpy.run_path(str(script), run_name="__main__")
        finally:
            server.shutdown()
            worker.join()
            game.close()
    return json.loads((output / "final.json").read_text()), client.states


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

    def test_pedals_match_native_physics(self):
        config = load(CONTROL)
        car, reference = Adapter(config), HillRacingEnv()
        self.addCleanup(car.close)
        self.addCleanup(reference.close)
        reference.reset(seed=config["seed"])
        before = car.fingerprint()
        car.observe()["road"].clear()
        with self.assertRaises(ValueError):
            car.step("boost")
        self.assertEqual(before, car.fingerprint())
        for action, key in (("gas", 1), ("reverse", 2), ("coast", 0)):
            expected = 0.0
            for _ in range(6):
                obs, r, over, stuck, _ = reference.step(key)
                expected += r
            result = car.step(action)
            self.assertAlmostEqual(result.reward, expected)
            self.assertEqual((result.terminated, result.truncated), (over, stuck))
            for field, values in obs.items():
                self.assertEqual(car.observe()[field], values.tolist())

    def check_replay(self, config, output, final, states):
        """Replay every logged pedal in a second, unwrapped upstream engine."""
        events = [json.loads(line) for line in (output / "episode.jsonl").read_text().splitlines()]
        self.assertEqual(events[0]["event"], "start")
        self.assertEqual(events[-1], {"event": "final", **final})
        steps = events[1:-1]
        self.assertEqual(len(steps), final["steps"])
        frames, _ = imageio_ffmpeg.count_frames_and_secs(str(output / "replay.mp4"))
        self.assertEqual(frames, len(steps) + 1)
        ref = HillRacingEnv()
        self.addCleanup(ref.close)
        obs, _ = ref.reset(seed=config["seed"])
        target = final["metrics"]["target"]

        def check_observation(index):
            state = states[index]
            self.assertEqual(state["done"], index == len(steps))
            actual = state["observation"]
            for field, values in obs.items():
                self.assertEqual(actual[field], values.tolist())
            body = ref.agent.car.chassis_body
            self.assertEqual(actual["velocity"], list(body.linearVelocity))
            self.assertEqual(actual["pitch"], -body.angle)
            self.assertEqual(actual["pitch_rate"], -body.angularVelocity)
            start = max(0, int(body.position.x * 2) - 2)
            self.assertEqual(actual["road"], [list(v) for v in ref.ground.ground_vectors[start:start + 45]])
            self.assertEqual(actual["ticks"], ref.step_counter)
            self.assertEqual(actual["crashed"], ref.agent.dead)
            self.assertEqual(actual["metres"], ref.agent.score)
            self.assertEqual(actual["target"], target)

        check_observation(0)
        keys = {"gas": 1, "reverse": 2, "coast": 0}
        total = 0.0
        for index, event in enumerate(steps, 1):
            self.assertEqual((event["event"], event["step"]), ("step", index))
            reward = 0.0
            for _ in range(6):
                obs, delta, over, stuck, _ = ref.step(keys[event["action"]])
                reward += delta
                if over or stuck or ref.agent.score >= target:
                    self.assertEqual(index, len(steps))
                    break
            check_observation(index)
            self.assertEqual(event["reward"], reward)
            total += reward
        self.assertEqual(final["return"], total)
        self.assertEqual((final["terminated"], final["truncated"]), (over, stuck))
        self.assertEqual(final["metrics"]["metres"], ref.agent.score)
        self.assertEqual(final["metrics"]["ticks"], ref.step_counter)

    def test_native_crash_and_stuck_preempt_the_hold(self):
        config = load(TASKS / "hillclimb-endurance-i01-standard")
        for pedal, ticks, flags in (("reverse", 52, (True, False)), ("coast", 1201, (False, True))):
            with self.subTest(pedal=pedal):
                car = Adapter(config)
                self.addCleanup(car.close)
                for _ in range(config["max_steps"]):
                    transition = car.step(pedal)
                    if transition.terminated or transition.truncated:
                        break
                self.assertEqual(car.metrics()["ticks"], ticks)
                self.assertEqual((transition.terminated, transition.truncated), flags)
                self.assertFalse(transition.policy_stop)
                with self.assertRaises(ValueError):
                    car.step("gas")

    def test_crash_on_finish_tick_keeps_four_checkpoints(self):
        config = load(CONTROL)
        metrics = {"win": 0, "metres": 25, "target": 25, "family": "meadow", "ticks": 153,
                   "decisions": 26, "crashed": True, "checkpoints": 0.8}
        final = {"metrics": metrics, "steps": 26, "success": False, "reason": "native_terminated",
                 "terminated": True, "truncated": False}
        validate_metrics(final, config)
        metrics["checkpoints"] = 1.0
        with self.assertRaises(ValueError):
            validate_metrics(final, config)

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

    def test_oracles_and_control(self):
        cases = [(task, task / "solution/solve.py", 1) for task in sorted(TASKS.glob("*-standard"))]
        self.assertEqual(len(cases), 9)
        cases.append((CONTROL, EXAM / "tests/benchmarks/hillclimb/loss.py", 0))
        for task, script, expected in cases:
            with self.subTest(task=task.name, score=expected), tempfile.TemporaryDirectory() as directory:
                output = Path(directory)
                final, states = play(task, script, output)
                self.assertEqual(final["reason"], "policy_stop" if expected else "step_limit", final.get("error"))
                self.check_replay(load(task), output, final, states)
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
