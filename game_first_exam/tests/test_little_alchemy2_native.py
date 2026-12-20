"""Native engines, standard client, and trusted grading for environment-only games."""
from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest


ROOT = Path(__file__).resolve().parents[2]
BENCHMARK = "little_alchemy2"


def setup_modules(benchmark):
    sys.path[:0] = [str(ROOT / directory) for directory in (
        f"game_first_exam/benchmarks/{benchmark}", "game_first_exam/runtime", "game_first_exam/images/live-replay-files/src",
        "game_first_exam/images/scoreboard-files/src", "scripts", "shared/connection",
    )]
    from game_schemas import register_schemas
    register_schemas()


def fixture(benchmark=BENCHMARK):
    return json.loads((ROOT / f"game_first_exam/tests/fixtures/{benchmark}-instance.json").read_text(encoding="utf-8"))


def assets():
    return Path("/assets")


@contextmanager
def public_game(instance, asset_dir=None):
    from adapter import Adapter
    from game_client import GameClient
    from serve import Handler, RecordedGame as Game
    from server import HTTPServer

    with TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Handler) as server:
        output = Path(tmp)
        server.game = game = Game.open(Adapter, instance, asset_dir, output)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            if game.final is not None:
                raise AssertionError((output / "episode.jsonl").read_text(encoding="utf-8"))
            yield GameClient(url=f"http://127.0.0.1:{server.server_port}", request_timeout=40), game, output
        except ValueError as exc:
            if game.final and game.final["reason"] == "environment_error":
                raise AssertionError((output / "episode.jsonl").read_text(encoding="utf-8")) from exc
            raise
        finally:
            server.shutdown()
            worker.join()
            game.close()


def score(output, instance):
    from grade import grade
    from metric_rules import validate_metrics

    final = json.loads((output / "final.json").read_text(encoding="utf-8"))
    return grade(final, instance, validate_metrics)


def play(client, action):
    state = client.observe()
    if state["done"]:
        raise AssertionError("episode ended unexpectedly")
    return client.step(action, expected_step=state["step"])


class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        setup_modules(BENCHMARK)

    def test_initial_and_invalid_requests(self):
        from config_schema import validate_instance
        from game_schemas import load_schema

        instance = fixture()
        bogus = {**instance, "unexpected": True}
        with self.assertRaises(ValueError):
            validate_instance(bogus)
        self.assertEqual(load_schema(BENCHMARK).BENCHMARK, BENCHMARK)
        with public_game(instance, assets()) as (client, game, output):
            initial = client.observe()["observation"]
            self.assertEqual(game.adapter.fingerprint(), instance["initial_state_sha256"])
            with self.assertRaises(ValueError):
                play(client, "\n")
            with self.assertRaises(ValueError):
                client.request("/final.json")
            self.assertEqual(client.observe()["observation"], initial)
            self.assertEqual(client.status()["step"], 0)
            self.assertEqual(game.adapter.fingerprint(), instance["initial_state_sha256"])
            game.finalize("agent_finished")
            self.assertFalse(score(output, instance)["infra_error"])

    def test_native_combinations_and_budget(self):
        from adapter import load_game
        instance = fixture()
        native = load_game(assets(), instance["release"]["asset_sha256"])
        with public_game(instance, assets()) as (client, _, output):
            for first, second in (("fire", "water"), ("water", "fire"), ("earth", "earth")):
                match, result, _ = native.check_combination(first, second)
                native.check_goals()
                obs = play(client, f"{first}+{second}")["observation"]
                self.assertEqual(obs["inventory"], sorted(native.inventory))
                self.assertEqual((obs["last"]["match"], obs["last"]["result"]), (bool(match), result))
            for i in range(3, instance["max_steps"]):
                last = client.step("unowned-element+water", expected_step=i)
                self.assertEqual(last["done"], i == 99)
            self.assertEqual(last["observation"]["inventory"], sorted(native.inventory))
            result = score(output, instance)
            self.assertEqual(result["reason"], "step_limit")
            self.assertEqual(result["return"], len(native.inventory) - 4)
            self.assertEqual(result["primary_score"], 1.25 * result["return"])

    def test_recorded_action_limits(self):
        instance = fixture()
        with public_game(instance, assets()) as (client, game, output):
            limit = client.spec()["action_schema"]["max_length"]
            self.assertEqual(limit, 256)
            action = "water+fire".ljust(limit)
            first = client.step(action, 0, "r" * 80)
            self.assertEqual(first["step"], 1)
            self.assertEqual(client.step(action, 0, "r" * 80), first)
            with self.assertRaisesRegex(ValueError, "invalid_action"):
                client.step(action + " ", 1)
            with self.assertRaisesRegex(ValueError, "invalid_request"):
                client.step("x" * 4096, 1)
            self.assertEqual(client.status()["step"], 1)
            game.finalize("agent_finished")
            self.assertEqual(score(output, instance)["primary_score"], 1.25)
            recording = json.loads((output / "recording.json").read_bytes())
            self.assertIsNone(recording["render_error"])
            self.assertEqual(recording["frames_written"], 2)
            self.assertGreater((output / "replay.mp4").stat().st_size, 0)

    def test_unrelated_items_and_retry(self):
        tasks = ROOT / "game_first_exam/tasks/little-alchemy2"
        for path in sorted(tasks.glob("*/tests/instance.json")):
            instance = json.loads(path.read_bytes())
            if not instance["targets"]:
                continue
            with self.subTest(name=instance["challenge"]), public_game(instance, assets()) as (client, game, output):
                self.assertEqual(client.spec()["targets"], instance["targets"])
                first = client.step("water+fire", 0, "same")
                self.assertEqual(first, client.step("water+fire", 0, "same"))
                self.assertEqual(first["step"], 1)
                self.assertTrue(first["observation"]["last"]["added"])
                game.finalize("agent_finished")
                verdict = score(output, instance)
                self.assertEqual(verdict["primary_score"], 0)
                self.assertEqual(verdict["native_metrics"]["discoveries"], 1)
                self.assertEqual(verdict["native_metrics"]["achieved"], [])


if __name__ == "__main__":
    unittest.main()
