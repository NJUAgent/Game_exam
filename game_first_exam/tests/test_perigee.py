"""Perigee native flight, launch budget, score and replay checks."""
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "benchmarks/perigee"), str(ROOT / "runtime")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from grade import grade
from metric_rules import flight_score, validate_metrics
from server import Game, InvalidAction

register_instance_schema(instance_schema)
NATIVE = Path(os.environ.get("PERIGEE_NATIVE", "/srv/native"))


class PerigeeTests(unittest.TestCase):
    def open_game(self, family="single-slingshot"):
        task = ROOT / "tasks/perigee" / f"perigee-{family}-i01-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        output = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, PERIGEE_REPLAY=str(output / "replay.html")))
        game = Game.open(Adapter, instance, task / "environment/sim", output)
        self.addCleanup(game.close)
        self.assertIsNone(game.final, game.final)
        return game, (task / "solution/launch.txt").read_text().strip()

    @staticmethod
    def submit(game, action, step=None, request_id=None):
        step = game.steps if step is None else step
        return game.submit({"action": action, "expected_step": step, "request_id": request_id or str(step)})

    @staticmethod
    def native(family, action):
        direct = """
            import { pathToFileURL } from "node:url";
            const [native, family, x, y] = process.argv.slice(1);
            const load = file => import(pathToFileURL(`${native}/src/${file}.js`));
            const { LEVELS, WORLD_BOUNDS } = await load("game/levels");
            const { createProbe } = await load("core/body");
            const { step } = await load("core/integrator");
            const { resolveShotOutcome } = await load("core/outcome");
            const { probeStart, planets, goal } = LEVELS.find(level => level.id === family);
            let probe = createProbe({ position: probeStart, velocity: { x: +x, y: +y } });
            let tick = 0;
            while (tick < 7200) {
              probe = step(probe, planets, (1 / 60) / 6);
              const status = resolveShotOutcome(probe, goal, planets, WORLD_BOUNDS);
              tick++;
              if (status) {
                console.log(JSON.stringify({ status, tick, position: probe.position }));
                break;
              }
            }
        """
        result = subprocess.run(
            ["node", "--input-type=module", "-e", direct, str(NATIVE), family, *action.split()],
            capture_output=True, text=True, check=True, timeout=5,
        )
        return json.loads(result.stdout)

    @staticmethod
    def native_preview(family):
        direct = """
            import { pathToFileURL } from "node:url";
            const [native, family] = process.argv.slice(1);
            const load = file => import(pathToFileURL(`${native}/src/${file}.js`));
            const { LEVELS, WORLD_BOUNDS } = await load("game/levels");
            const { createProbe } = await load("core/body");
            const { predict } = await load("core/trajectory");
            const { probeStart, planets } = LEVELS.find(level => level.id === family);
            const probe = createProbe({ position: probeStart, velocity: { x: 0, y: 0 } });
            console.log(JSON.stringify(predict(probe, planets, {
              dt: (1 / 60) / 6, steps: 400, bounds: WORLD_BOUNDS,
            })));
        """
        result = subprocess.run(
            ["node", "--input-type=module", "-e", direct, str(NATIVE), family],
            capture_output=True, text=True, check=True, timeout=5,
        )
        return json.loads(result.stdout)

    def test_native_oracles_and_offline_replay(self):
        for family in instance_schema.CHALLENGES:
            with self.subTest(family=family):
                game, action = self.open_game(family)
                before = game.observe()["observation"]
                self.assertEqual(before, game.observe()["observation"])
                self.assertNotIn("solution", before)
                self.assertTrue(all("mass" not in planet for planet in before["planets"]))
                self.assertIsNone(before["preview"])
                self.assertEqual(game.spec()["reset_budget"], 0)
                command = f"LAUNCH {action}"
                reply = self.submit(game, command)
                self.assertEqual(self.submit(game, command, step=game.steps - 1), reply)
                with self.assertRaisesRegex(ValueError, "episode closed"):
                    self.submit(game, command, request_id="another")
                self.assertTrue(reply["done"])
                result = reply["observation"]["last_flight"]
                native = self.native(family, action)
                self.assertEqual(result["status"], native["status"])
                self.assertEqual(result["flight_ticks"], native["tick"])
                self.assertEqual(result["trajectory"][-1], {"tick": native["tick"], **native["position"]})
                self.assertEqual(grade(game.final, game.instance, validate_metrics)["primary_score"], 100)
                html = (game.output / "replay.html").read_text()
                data = json.loads(html.split("const { layout, positions, result } = ", 1)[1].split(";\n", 1)[0])
                self.assertEqual(len(data["positions"]), native["tick"] + 1)
                self.assertEqual(data["positions"][0], before["probeStart"])
                self.assertEqual(data["positions"][-1], native["position"])
                self.assertEqual(data["result"]["status"], native["status"])
                self.assertIn("Copyright (c) 2026 Charlie Krug", html)
                self.assertNotIn("intended gravity-assist solution", html)
                game.final["metrics"]["par"] += 1
                with self.assertRaisesRegex(ValueError, "invalid Perigee flight accounting"):
                    grade(game.final, game.instance, validate_metrics)

    def test_invalid_missing_and_out_of_speed_launches(self):
        game, _ = self.open_game()
        for action in ("0 0", "LAUNCH Infinity 0", "PREVIEW 0 0\n", "LAUNCH 0.1234567 0", "LAUNCH 0  0"):
            with self.assertRaises(InvalidAction):
                self.submit(game, action)
        self.assertEqual(game.steps, 0)
        game.finalize("agent_finished")
        self.assertEqual(grade(game.final, game.instance, validate_metrics)["primary_score"], 0)

        game, _ = self.open_game()
        reply = self.submit(game, "LAUNCH 120 120")
        self.assertEqual(reply["observation"]["status"], "Over speed limit")
        self.assertEqual(reply["observation"]["shots"], 0)
        self.assertEqual(reply["observation"]["shots_remaining"], 1)
        self.assertFalse(reply["done"])
        game.close()
        self.assertEqual(grade(game.final, game.instance, validate_metrics)["primary_score"], 0)
        self.assertFalse((game.output / "replay.html").exists())

    def test_preview_does_not_launch_and_uses_the_public_grid(self):
        game, _ = self.open_game("twin-well-balance")
        reply = self.submit(game, "PREVIEW 0 0")
        state = reply["observation"]
        self.assertEqual(state["previews_remaining"], instance_schema.PREVIEWS - 1)
        self.assertEqual(state["shots"], 0)
        self.assertEqual(state["status"], "Preview")
        path = self.native_preview("twin-well-balance")
        ticks = sorted(set(range(0, len(path), 30)) | {len(path) - 1})
        grid = 6
        self.assertEqual(state["preview_grid"], grid)
        expected = [
            {"tick": tick, **{axis: grid * math.floor(value / grid + 0.5) for axis, value in path[tick].items()}}
            for tick in ticks
        ]
        self.assertEqual(state["preview"], expected)
        self.assertIsNone(self.submit(game, "PREVIEW 120 0")["observation"]["preview"])
        for _ in range(instance_schema.PREVIEWS - 2):
            self.submit(game, "PREVIEW 120 0")
        reply = self.submit(game, "PREVIEW 120 0")
        self.assertEqual(reply["observation"]["status"], "Preview limit")
        self.assertTrue(reply["done"])
        self.assertEqual(game.final["reason"], "step_limit")
        game.close()
        self.assertEqual(grade(game.final, game.instance, validate_metrics)["primary_score"], 0)

    def test_native_collision_miss_and_flight_budget(self):
        for family, action, status, reason in (
            ("single-slingshot", "0 0", "Crashed", "native_terminated"),
            ("single-slingshot", "-128 0", "Missed", "native_terminated"),
            ("twin-well-balance", "11.950695 115.743271", "Flight limit", "native_truncated"),
        ):
            with self.subTest(status=status):
                game, _ = self.open_game(family)
                started = game.observe()["observation"]["probeStart"]
                reply = self.submit(game, f"LAUNCH {action}")
                obs = reply["observation"]
                self.assertEqual(obs["status"], status)
                self.assertEqual(obs["shots"], 1)
                self.assertEqual(obs["shots_remaining"], 0)
                path = obs["last_flight"]["trajectory"]
                self.assertEqual(path[0], {"tick": 0, **started})
                self.assertEqual(path[-1]["tick"], obs["last_flight"]["flight_ticks"])
                self.assertTrue(reply["done"])
                self.assertEqual(game.final["reason"], reason)
                self.assertEqual(grade(game.final, game.instance, validate_metrics)["primary_score"], 0)

    def test_partial_credit_and_second_launch_is_rejected(self):
        game, winning_action = self.open_game()
        self.submit(game, "LAUNCH 120 120")  # Spends a command without flying.
        reply = self.submit(game, "LAUNCH -75.598554 104.342")
        self.assertTrue(reply["done"])
        self.assertEqual(reply["observation"]["proximity_score"], 99)
        replay = (game.output / "replay.html").read_bytes()
        with self.assertRaisesRegex(ValueError, "episode closed"):
            self.submit(game, f"LAUNCH {winning_action}")
        self.assertEqual((game.output / "replay.html").read_bytes(), replay)
        result = grade(game.final, game.instance, validate_metrics)
        self.assertEqual(result["reason"], "native_terminated")
        self.assertEqual(result["primary_score"], 99)
        self.assertEqual(result["success"], 0)
        flights = game.final["metrics"]["flights"]
        flights.append(flights[0].copy())
        with self.assertRaisesRegex(ValueError, "invalid Perigee flight accounting"):
            grade(game.final, game.instance, validate_metrics)
        flights.pop()
        game.final["metrics"]["proximity_score"] = 100
        with self.assertRaisesRegex(ValueError, "inconsistent Perigee score"):
            grade(game.final, game.instance, validate_metrics)

    def test_single_launch_can_win_on_last_command(self):
        game, action = self.open_game()
        for _ in range(instance_schema.PREVIEWS):
            self.submit(game, "PREVIEW 120 120")
        reply = self.submit(game, f"LAUNCH {action}")
        self.assertTrue(reply["done"])
        self.assertEqual(reply["steps_remaining"], 0)
        self.assertEqual(game.final["reason"], "native_terminated")
        self.assertEqual(grade(game.final, game.instance, validate_metrics)["primary_score"], 100)

    def test_scoring_boundaries(self):
        for status, distance, score in (
            ("Goal reached", 16, 100), ("Missed", 16.01, 99),
            ("Crashed", 32, 50), ("Missed", 48, 0), ("Flight limit", 64, 0),
        ):
            self.assertEqual(flight_score({"status": status, "closest_distance": distance}, 16), score)

    def test_configuration_rejects_changes(self):
        game, _ = self.open_game()
        for field, value in (("seed", 1), ("family", "wraparound"), ("max_steps", 37),
                             ("observation_profile", "native-retry-v1")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_instance({**game.instance, field: value})


if __name__ == "__main__":
    unittest.main()
