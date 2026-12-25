"""Regression checks for the frozen Lite mapping, public observations and native verdicts."""

import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "game_first_exam/benchmarks/stardojo"
sys.path[:0] = [str(ROOT / "game_first_exam/runtime"), str(SOURCE), str(ROOT / "scripts")]
import files_image
import instance_schema
from game_schemas import load_schema
from grade import grade
from metric_rules import validate_metrics
from set_agent_egress import HOSTS


class StarDojoCatalogTests(unittest.TestCase):
    def test_suite_covers_every_original_lite_entry(self):
        suite = tomllib.loads((ROOT / "configs/game_suites/stardojo-lite.toml").read_text())
        self.assertEqual(suite["tier"], "evaluation")
        actual = set()
        for row in suite["tasks"]:
            task = ROOT / "game_first_exam/tasks/stardojo" / row["name"]
            instance = json.loads((task / "tests/instance.json").read_text())
            self.assertEqual(instance, json.loads((task / "environment/sim/instance.json").read_text()))
            instance_schema.validate(instance)
            self.assertEqual(instance["observation_profile"], instance_schema.OBSERVATION_PROFILE)
            config = tomllib.loads((task / "task.toml").read_text())
            for phase in ("agent", "environment"):
                self.assertEqual(config[phase]["network_mode"], "allowlist")
                self.assertCountEqual(config[phase]["allowed_hosts"], HOSTS)
            self.assertNotIn(instance["env_id"], actual)
            actual.add(instance["env_id"])
        self.assertEqual(actual, set(instance_schema.CATALOG))
        self.assertEqual(len(actual), 100)
        self.assertEqual(Counter(item["difficulty"] for item in instance_schema.CATALOG.values()),
                         {"easy": 56, "medium": 27, "hard": 17})

    def test_manual_and_agent_boundary(self):
        manual = SOURCE / "game_manual.md"
        text = manual.read_text().casefold()
        public = {
            "/app/game_client.py": ROOT / "game_first_exam/runtime/game_client.py",
            "/app/service_connection.py": ROOT / "shared/connection/service_connection.py",
            "/app/game_manual.md": manual,
        }
        tasks = list((ROOT / "game_first_exam/tasks/stardojo").glob("*/instruction.md"))
        self.assertEqual(len(tasks), 100)
        for path in tasks:
            with self.subTest(task=path.parent.name):
                dockerfile = path.parent / "environment/Dockerfile"
                self.assertEqual(files_image.copied_from(dockerfile), (public, []))
                copies = re.findall(r"(?im)^\s*(?:COPY|ADD)\s+.*$", dockerfile.read_text())
                self.assertEqual(len(copies), len(public))
                self.assertIn("chmod 0444 /app/game_manual.md", dockerfile.read_text())
                body = path.read_text()
                query = re.search(r"grep -in '([a-z ]+)' /app/game_manual\.md", body)
                self.assertIsNotNone(query)
                self.assertIn(query[1], text)
                config = tomllib.loads((path.parent / "task.toml").read_text())
                self.assertIn(config["task"]["description"], body)
                example = body.split("```python\n")[1].split("```")[0]
                self.assertFalse(any(isinstance(node, ast.Attribute) and node.attr == "step"
                                     for node in ast.walk(ast.parse(example))))

    def test_mod_profile_and_legacy_binding(self):
        manifest = json.loads((SOURCE / "vendor/StardojoMod/manifest.json").read_text())
        self.assertEqual(manifest["Version"], instance_schema.VERSIONS["stardojomod"])
        path = next((ROOT / "game_first_exam/tasks/stardojo").glob("*/tests/instance.json"))
        case = json.loads(path.read_text())
        case["observation_profile"] = "local-rgb-v2"
        with self.assertRaises(ValueError):
            instance_schema.validate(case)
        case["engine_versions"] = instance_schema.LEGACY_VERSIONS
        entry = instance_schema.CATALOG[case["env_id"]]
        case["initial_state_sha256"] = instance_schema.initial_binding(entry, case["engine_versions"])
        instance_schema.validate(case)
        case["observation_profile"] = instance_schema.OBSERVATION_PROFILE
        with self.assertRaises(ValueError):
            instance_schema.validate(case)

    def test_original_save_bytes_match_catalog(self):
        for task in instance_schema.CATALOG.values():
            save = next((SOURCE / "vendor/env/tasks/saves" / task["save"]).glob("StarDojo_*"))
            for file, expected in task["save_sha256"].items():
                self.assertEqual(hashlib.sha256((save / file).read_bytes()).hexdigest(), expected)


class StarDojoEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        load_schema("stardojo")
        cls.cases = {}
        for path in (ROOT / "game_first_exam/tasks/stardojo").glob("*/tests/instance.json"):
            case = json.loads(path.read_text())
            cls.cases[case["env_id"]] = case

    @staticmethod
    def evidence(case, quantity, success, steps=1):
        encoded = json.dumps(case, sort_keys=True, separators=(",", ":")).encode()
        final = {k: case[k] for k in ("benchmark", "env_id", "seed", "max_steps", "initial_state_sha256")}
        return {
            **final, "schema": case["protocol"], "instance_sha256": hashlib.sha256(encoded).hexdigest(),
            "finalized": True, "result_valid": True, "sim_error": 0, "elapsed_seconds": 1,
            "steps": steps, "invalid_actions": 0, "budget_exhausted": steps == case["max_steps"],
            "success": success, "terminated": success, "truncated": False, "return": float(success),
            "reason": "native_terminated" if success else "agent_finished",
            "end_source": "native" if success else "agent",
            "metrics": {"native_quantity": quantity, "native_steps": steps, "success": int(success)},
        }

    def test_completion_boundary_for_every_task(self):
        self.assertEqual(self.cases.keys(), instance_schema.CATALOG.keys())
        for env_id, case in self.cases.items():
            with self.subTest(task=env_id):
                target = instance_schema.CATALOG[env_id]["quantity"]
                for success, quantity in ((True, target), (False, target - 1)):
                    final = self.evidence(case, quantity, success)
                    score = grade(final, case, validate_metrics)
                    self.assertTrue(score["result_valid"])
                    self.assertEqual(score["primary_score"], int(success))

                    # F01 and its converse. Change only the native progress field.
                    final["metrics"]["native_quantity"] = target - 1 if success else target
                    with self.assertRaises(ValueError):
                        validate_metrics(final, case)
                    with self.assertRaises(ValueError):
                        grade(final, case, validate_metrics)

    def test_native_progress_encodings(self):
        for env_id, quantity, success in (
            ("crafting/craft_1_cherry_bomb", 2, True),
            ("social/sell_5_parsnip_to_pierre", 10, True),
            ("social/upgrade_to_large_pack", 12, True),
            ("exploration/quit_1_quest", -1, False),
            ("social/earn_100_friendship_with_elliott", 99, False),
        ):
            with self.subTest(task=env_id):
                case = self.cases[env_id]
                final = self.evidence(case, quantity, success)
                self.assertEqual(grade(final, case, validate_metrics)["primary_score"], int(success))
        for env_id in ("exploration/go_to_bed", "exploration/go_to_coop"):
            case = self.cases[env_id]
            with self.subTest(task=env_id), self.assertRaises(ValueError):
                grade(self.evidence(case, 2, True), case, validate_metrics)

    def test_malformed_progress_and_inconsistent_terminal_fields(self):
        case = self.cases["crafting/craft_1_cherry_bomb"]
        for quantity in (True, 1.0, 1.5, "1", None, float("nan"), float("inf")):
            with self.subTest(quantity=quantity), self.assertRaises(ValueError):
                grade(self.evidence(case, quantity, True), case, validate_metrics)
        with self.assertRaises(ValueError):
            grade(self.evidence(case, -1, False), case, validate_metrics)
        for field, value in (("success", False), ("terminated", False), ("truncated", True),
                             ("return", 0), ("reason", "agent_finished"), ("metrics.success", 0),
                             ("metrics.success", True), ("metrics.native_steps", 2)):
            with self.subTest(field=field, value=value):
                final = self.evidence(case, 1, True)
                if field.startswith("metrics."):
                    final["metrics"][field.split(".")[1]] = value
                else:
                    final[field] = value
                with self.assertRaises(ValueError):
                    validate_metrics(final, case)
                with self.assertRaises(ValueError):
                    grade(final, case, validate_metrics)

    def test_zero_and_last_step(self):
        case = self.cases["farming/water_5_crop_with_watering_can"]
        zero = self.evidence(case, 0, False, steps=0)
        self.assertEqual(grade(zero, case, validate_metrics)["primary_score"], 0)
        for quantity, success in ((1, False), (5, True)):
            with self.subTest(quantity=quantity), self.assertRaises(ValueError):
                grade(self.evidence(case, quantity, success, steps=0), case, validate_metrics)
        for quantity, success in ((4, False), (5, True)):
            final = self.evidence(case, quantity, success, steps=case["max_steps"])
            if not success:
                final.update(reason="step_limit", end_source="budget")
            self.assertEqual(grade(final, case, validate_metrics)["primary_score"], int(success))


if __name__ == "__main__":
    unittest.main()
