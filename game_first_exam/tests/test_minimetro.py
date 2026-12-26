"""Player protocol, native goldens and live service boundary tests."""
import base64
import hashlib
import io
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

GAME = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(GAME / "runtime"), str(GAME / "benchmarks/minimetro"),
                str(GAME.parent / "shared/connection")]
import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema, validate_instance
from game_client import GameClient
from grade import grade
from metric_rules import validate_metrics
from server import Game, Handler, HTTPServer

register_instance_schema(instance_schema)
FULL = os.environ.get("MINIMETRO_FULL") == "1"
TASKS = GAME / "tasks/minimetro"
GOLDENS = json.loads((GAME / "tests/benchmarks/minimetro/native.json").read_text())


def instance(task):
    return json.loads((task / "tests/instance.json").read_text())


def pixel_hash(adapter):
    observation = adapter.observe()
    assert set(observation) == {"image_png_base64"}
    image = Image.open(io.BytesIO(base64.b64decode(observation["image_png_base64"])))
    assert image.size == (192, 108) and image.mode == "RGB"
    assert np.array_equal(np.asarray(image), adapter.frame())
    return hashlib.sha256(np.asarray(image).transpose(2, 0, 1).tobytes()).hexdigest()


class PlayerTests(unittest.TestCase):
    def setUp(self):
        self.config = instance(TASKS / "minimetro-classic-i01-standard")

    def test_native_panel_and_representative_full_episodes(self):
        budgets = {"classic": None, "river": 3, "delta": 4, "lake": 3}
        self.assertEqual(len(GOLDENS), 40)
        seen = set()
        for name, (steps, deliveries, digest) in GOLDENS.items():
            task = TASKS / name
            cfg = validate_instance(instance(task))
            family, seed = cfg["family"], cfg["seed"]
            seen.add((family, seed))
            with self.subTest(name=name):
                a = Adapter(cfg)
                try:
                    self.assertEqual(a.env._map_definition.tunnel_budget, budgets[family])
                    self.assertEqual(a.fingerprint(), cfg["initial_state_sha256"])
                    initial = pixel_hash(a)
                    self.assertEqual(a.fingerprint(), cfg["initial_state_sha256"])
                    if not FULL and seed != (4 if family == "delta" else 0):
                        continue
                    actions = json.loads((task / "solution/actions.json").read_text())
                    rows = []
                    for j in range(steps):
                        action = actions[j] if j < len(actions) else "0 0 0"
                        result = a.step(action)
                        metrics = a.metrics()
                        rows.append([list(map(int, action.split())), pixel_hash(a), result.reward,
                                     result.terminated, result.truncated,
                                     metrics["simulation_time_ms"], metrics["deliveries"]])
                    self.assertTrue(result.terminated)
                    self.assertEqual(sum(row[2] for row in rows), deliveries)
                    final = {"steps": steps, "terminated": True, "truncated": False,
                             "metrics": metrics, "return": deliveries, "success": deliveries > 0, "sim_error": 0}
                    validate_metrics(final, cfg)
                    with self.assertRaisesRegex(ValueError, "impossible player clock"):
                        validate_metrics(dict(final, metrics=dict(metrics, simulation_time_ms=400 * steps - 1)), cfg)
                    raw = json.dumps([initial, rows], separators=(",", ":")).encode()
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
                finally:
                    a.close()
        self.assertEqual(seen, {(m, s) for m in budgets for s in range(10)})

    def test_manual_controls_hit_the_named_native_buttons(self):
        """Interpret the published action grid as a player would, on every map."""
        from geometry.point import Point
        from rl.protocol import map_action_coordinate

        manual = (GAME / "benchmarks/minimetro/public/PLAYER_MANUAL.md").read_text()
        toolbar = manual.split("## 2. Toolbar\n", 1)[1].split("## 3.", 1)[0]
        rows = [line for line in toolbar.splitlines() if line.startswith("|") and "(" in line]
        self.assertEqual(len(rows), 5)
        points = {}
        for line in rows:
            fields = [field.strip() for field in line.strip("|").split("|")]
            points[fields[0]] = [tuple(map(int, cell.strip("()").split(","))) for cell in fields[1:]]
        self.assertEqual(set(points), {"1", "2", "3", "4", "Click point"})

        for family in ("classic", "river", "delta", "lake"):
            task = TASKS / f"minimetro-{family}-i01-standard"
            a = Adapter(instance(task))
            try:
                m = a.env._mediator

                def hit(point):
                    return m.get_containing_entity(Point(*map_action_coordinate(*point)))

                for index, circle in enumerate(m.path_buttons, 1):
                    with self.subTest(family=family, slot=index):
                        buttons = [hit(point) for point in points[str(index)]]
                        self.assertIs(buttons[-1], circle)
                        self.assertEqual([b.operation for b in buttons[:-1]],
                                         ["assign", "unassign", "attach", "detach"])
                        self.assertTrue(all(b.path_button is circle for b in buttons[:-1]))
                self.assertEqual([hit(point).action for point in points["Click point"]],
                                 ["pause", "speed_1", "speed_2", "speed_4"])

                def click(point):
                    x, y = point
                    a.step(f"2 {x} {y}")
                    a.step(f"3 {x} {y}")

                click(points["Click point"][0])
                a.step("7 0 0")
                self.assertTrue(m.is_paused)
                click(points["Click point"][1])
                self.assertFalse(m.is_paused)
                self.assertEqual(m.game_speed_multiplier, 1)
                # Stop the offline demonstration at the end of its first drag.
                for command in json.loads((task / "solution/actions.json").read_text()):
                    a.step(command)
                    if command.startswith("3 "):
                        break
                self.assertEqual((len(m.paths), len(m.metros)), (1, 0))
                plus, _, attach, detach, circle = points["1"]
                click(plus)
                self.assertEqual(len(m.metros), 1)
                click(attach)
                self.assertEqual(len(m.metros[0].carriages), 1)
                click(detach)
                self.assertEqual(len(m.metros[0].carriages), 0)
                # Toolbar operations follow the release point, even after pressing +.
                a.step(f"2 {plus[0]} {plus[1]}")
                a.step(f"3 {circle[0]} {circle[1]}")
                self.assertEqual((len(m.paths), len(m.metros)), (0, 0))
            finally:
                a.close()

    def test_public_example_is_read_only_on_each_map(self):
        for family in ("classic", "river", "delta", "lake"):
            task = TASKS / f"minimetro-{family}-i01-standard"
            with self.subTest(family=family), tempfile.TemporaryDirectory() as tmp, \
                    HTTPServer(("127.0.0.1", 0), Handler) as http:
                game = http.game = Game.open(Adapter, instance(task), None, tmp)
                thread = threading.Thread(target=http.serve_forever, daemon=True)
                thread.start()
                try:
                    client = GameClient(f"http://127.0.0.1:{http.server_port}")
                    script = (task / "instruction.md").read_text().split("```python\n")[1].split("```")[0]
                    self.assertNotIn("game.step(", "\n".join(
                        line for line in script.splitlines() if not line.lstrip().startswith("#")))
                    self.assertEqual(client.spec()["reset_budget"], 0)
                    self.assertIsNone(game.started)
                    obs = client.observe()
                    self.assertIsNotNone(game.started)
                    self.assertEqual((obs["step"], obs["done"], obs["steps_remaining"]), (0, False, None))
                    path = Path(tmp) / "map.png"
                    self.assertTrue(client.save_image(obs, path))
                    with Image.open(path) as image:
                        self.assertEqual((image.size, image.mode), ((192, 108), "RGB"))
                    self.assertEqual(client.observe()["observation"], obs["observation"])
                    self.assertEqual(client.status(), {"step": 0, "done": False})
                    with self.assertRaises(ValueError):
                        client.step("1 00 0", 0)
                    self.assertEqual(client.step("0 0 0", 0)["step"], 1)
                    with self.assertRaises(ValueError):
                        client.step("0 0 0", 0)
                    self.assertEqual(client.status()["step"], 1)
                    game.finalize("agent_finished")
                    self.assertEqual(grade(game.final, instance(task), validate_metrics)["primary_score"], 0)
                finally:
                    http.shutdown()
                    thread.join()
                    game.close()

    def test_service_retry_clock_and_grade(self):
        with tempfile.TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Handler) as http:
            game = http.game = Game.open(Adapter, self.config, None, tmp)
            thread = threading.Thread(target=http.serve_forever, daemon=True)
            thread.start()
            try:
                client = GameClient(f"http://127.0.0.1:{http.server_port}")
                self.assertEqual(client.spec()["reset_budget"], 0)
                self.assertIsNone(game.started)
                for bad in ["0 192 0", "0 0 108", "8 0 0", "0 0 0\n", "1 00 0", True, [0, 0, 0]]:
                    with self.assertRaises(ValueError):
                        client.step(bad, 0)
                self.assertEqual(client.status()["step"], 0)
                self.assertIsNone(game.started)
                first = client.step("4 0 0", 0, "once")
                self.assertIsNotNone(game.started)
                self.assertEqual(first, client.step("4 0 0", 0, "once"))
                for rid in ("once", "stale"):
                    with self.assertRaises(ValueError):
                        client.step("0 0 0", 0, rid)
                for j, (action, ms) in enumerate([("0 0 0", 0), ("4 0 0", 100), ("7 0 0", 500),
                                                   ("2 191 107", 900), ("3 191 107", 1300)], 1):
                    client.step(action, j)
                    self.assertEqual(game.adapter.metrics()["simulation_time_ms"], ms)
                game.finalize("agent_finished")
                with self.assertRaises(ValueError):
                    client.step("0 0 0", 6)
                self.assertEqual(grade(game.final, self.config, validate_metrics)["primary_score"], 0)
                for bad in ({"return": 1}, {"success": True}, {"metrics": {}}, {"steps": 36000}):
                    with self.assertRaises(ValueError):
                        grade({**game.final, **bad}, self.config, validate_metrics)
            finally:
                http.shutdown()
                thread.join()
                game.close()

    def test_clock_reachability(self):
        from game_clock import FixedStepClock
        from itertools import accumulate

        ticks = FixedStepClock().take_exact_steps(self.config["fixed_ticks"])
        self.assertEqual(ticks, (17, 17, 16, 17, 17, 16))
        # Enumerate short runs independently, including unused decisions spent paused.
        final = {"terminated": False, "truncated": False, "sim_error": 0, "return": 0,
                 "success": False, "metrics": {"deliveries": 0, "simulation_time_ms": 0}}
        totals = {0}
        for steps in range(5):
            final["steps"] = steps
            for ms in range(400 * steps + 1):
                final["metrics"]["simulation_time_ms"] = ms
                if ms in totals:
                    validate_metrics(final, self.config)
                else:
                    with self.assertRaisesRegex(ValueError, "impossible player clock"):
                        validate_metrics(final, self.config)
            totals = {t + speed * sum(ticks) for t in totals for speed in (0, 1, 2, 4)}

        # Only game over can interrupt an active decision, including at the horizon.
        limit = self.config["native_max_steps"]
        final.update(steps=limit, terminated=True)
        for speed in (1, 2, 4):
            for prefix in accumulate(ticks):
                final["metrics"]["simulation_time_ms"] = 40000 + speed * prefix
                validate_metrics(final, self.config)
        for ms in (39900, 40001, 40016, 40033, 40099, 400 * limit - 100, 400 * limit - 1):
            final["metrics"]["simulation_time_ms"] = ms
            with self.assertRaisesRegex(ValueError, "impossible player clock"):
                validate_metrics(final, self.config)
        final.update(terminated=False, truncated=True)
        for ms in (0, 100, 400 * limit):
            final["metrics"]["simulation_time_ms"] = ms
            validate_metrics(final, self.config)
        final["metrics"]["simulation_time_ms"] = 40017
        with self.assertRaisesRegex(ValueError, "impossible player clock"):
            validate_metrics(final, self.config)

    def test_native_game_over_priority_and_horizon(self):
        for limit in (4, 400):
            a = Adapter(self.config)
            try:
                a.env.max_episode_steps = limit  # Diagnostic only. Frozen tasks use 36,000.
                for _ in range(limit):
                    result = a.step("0 0 0")
                self.assertEqual((result.terminated, result.truncated), (limit == 400, limit == 4))
                self.assertEqual(a.metrics()["deliveries"], 0)
            finally:
                a.close()

    def test_spending_does_not_decrease_deliveries(self):
        a = Adapter(self.config)
        try:
            economy = a.env._mediator._progression
            price = economy.get_purchase_price_for_path_button_idx(1)
            for _ in range(price):
                economy.record_delivery()
            self.assertTrue(economy.can_purchase_path_button_idx(1))
            economy.record_path_purchase(price)
            self.assertEqual(economy.line_credits, 0)
            self.assertEqual(a.metrics()["deliveries"], price)
        finally:
            a.close()


if __name__ == "__main__":
    unittest.main()
