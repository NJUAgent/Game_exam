"""Native Screeps orders, public observations and live grading."""
from contextlib import contextmanager
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest


ROOT = Path(__file__).resolve().parents[2]
BENCHMARK = "screeps"


def setup_modules(benchmark):
    sys.path[:0] = [str(ROOT / directory) for directory in (
        f"game_first_exam/benchmarks/{benchmark}", "game_first_exam/runtime", "game_first_exam/images/live-replay-files/src",
        "scripts", "shared/connection",
    )]
    from game_schemas import register_schemas
    register_schemas()


def instance_for(task):
    return json.loads((ROOT / "game_first_exam/tasks/screeps" / task / "tests/instance.json").read_bytes())


@contextmanager
def public_game(instance):
    from adapter import Adapter
    from game_client import GameClient
    from server import Handler, HTTPServer
    from serve import RecordedGame as Game

    with TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Handler) as server:
        output = Path(tmp)
        server.game = game = Game.open(Adapter, instance, None, output)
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

        instance = instance_for("screeps-expand-i01-standard")
        bogus = {**instance, "unexpected": True}
        with self.assertRaises(ValueError):
            validate_instance(bogus)
        self.assertEqual(load_schema(BENCHMARK).BENCHMARK, BENCHMARK)
        with public_game(instance) as (client, game, output):
            initial = client.observe()["observation"]
            self.assertEqual(game.adapter.fingerprint(), instance["initial_state_sha256"])
            with self.assertRaises(ValueError):
                play(client, "\n")
            with self.assertRaises(ValueError):
                client.request("/final.json")
            self.assertEqual(client.observe()["observation"], initial)
            with self.assertRaises(ValueError):
                play(client, "tick")
            self.assertEqual(client.status()["step"], 0)
            self.assertEqual(game.adapter.fingerprint(), instance["initial_state_sha256"])
            game.finalize("agent_finished")
            self.assertFalse(score(output, instance)["infra_error"])

    def test_exam_rooms_and_orders(self):
        tasks = ROOT / "game_first_exam/tasks/screeps"
        for path in sorted(tasks.glob("*/tests/instance.json")):
            instance = json.loads(path.read_bytes())
            with self.subTest(room=instance["env_id"]), public_game(instance) as (client, game, output):
                self.assertEqual(game.adapter.fingerprint(), instance["initial_state_sha256"])
                state = client.observe()["observation"]
                construction = instance["family"] == "allocate"
                self.assertEqual("built" in state, construction)
                self.assertEqual(len(state["source_energy"]), 3 if construction else 2)
                self.assertEqual(bool(state["walls"]), instance["family"] != "expand")
                choices = client.spec()["action_schema"]["enum"]
                self.assertEqual(len(choices), 363 if construction else 147)
                self.assertEqual("wait build harvest-shared" in choices, construction)
                step = play(client, "spawn-B wait wait")
                self.assertEqual(step["observation"]["creeps"][0][0], "B")
                self.assertEqual(step["observation"]["delivered"], [0, 0])
                game.finalize("agent_finished")
                result = score(output, instance)
                self.assertEqual(result["primary_metric"], "objective_fraction")
                self.assertEqual(result["primary_score"], 0)

    def test_private_dispatch_and_stage(self):
        from unittest.mock import patch
        from instance_schema import targets

        instance = instance_for("screeps-allocate-i03-standard")
        ticket = "a" * 64 + ":2:D4-1:3"
        with patch.dict("os.environ", SCREEPS_SESSION=ticket), public_game(instance) as (client, game, output):
            self.assertNotIn(ticket, json.dumps(client.spec()))
            step = client.observe()
            for tick in range(301):
                state = step["observation"]
                self.assertEqual(state["order"], targets("D4-1", 3) if tick >= 180 else None)
                self.assertNotIn("assignment", state)
                self.assertNotIn("plan_sha256", state)
                self.assertNotIn("round", state)
                if tick < 299:
                    self.assertIsNone(state["checkpoint"])
                else:
                    self.assertEqual(state["checkpoint"], dict(ticks=299, delivered=[0, 0], upgraded=[0, 0], built=0))
                if tick < 300:
                    step = client.step("wait wait wait", expected_step=tick)
            game.finalize("agent_finished")
            result = score(output, instance)
            self.assertEqual(result["native_metrics"]["round"], 2)
            self.assertEqual(result["primary_score"], 0)

    def test_native_shared_mining_and_partial_build(self):
        instance = instance_for("screeps-allocate-i01-standard")
        with public_game(instance) as (client, game, output):
            initial = client.observe()["observation"]
            step = play(client, "spawn-A wait wait")
            for _ in range(55):
                state = step["observation"]
                _, x, y, energy = state["creeps"][0]
                target = state["site"] if energy else state["sources"][2]
                distance = max(abs(x - target[0]), abs(y - target[1]))
                if energy:
                    order = "build" if distance <= 3 else "to-site"
                else:
                    order = "harvest-shared" if distance <= 1 else "to-shared"
                step = client.step(f"wait {order} wait", expected_step=step["step"])
                if step["observation"]["built"]:
                    break
            end = step["observation"]
            self.assertEqual(end["built"], 2)
            self.assertEqual(end["source_energy"][2], initial["source_energy"][2] - 2)
            self.assertEqual(end["delivered"], [0, 0])
            self.assertEqual(end["upgraded"], [0, 0])
            game.finalize("agent_finished")
            self.assertEqual(score(output, instance)["native_metrics"]["built"], 2)

    def test_private_orders_do_not_change_initial_frame(self):
        from unittest.mock import patch

        instance = instance_for("screeps-coordinate-i01-standard")
        snapshots = []
        for order in (1, 2, 3):
            ticket = str(order) * 64 + f":{order}:S3-1:{order}"
            with patch.dict("os.environ", SCREEPS_SESSION=ticket), public_game(instance) as (client, game, output):
                state = client.observe()["observation"]
                self.assertIsNone(state["order"])
                with patch.object(game.adapter, "metrics", side_effect=AssertionError("private score in frame")):
                    snapshots.append((client.spec(), state, game.adapter.frame().tobytes()))
                game.finalize("agent_finished")
                self.assertEqual(score(output, instance)["native_metrics"]["assignment"], order)
        self.assertEqual(snapshots[0], snapshots[1])
        self.assertEqual(snapshots[0], snapshots[2])


if __name__ == "__main__":
    unittest.main()
