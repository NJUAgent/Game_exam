"""Regression checks for the frozen Lite mapping, public observations and native verdicts."""

import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import Mock, mock_open, patch

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "game_first_exam/benchmarks/stardojo"
sys.path[:0] = [str(ROOT / "game_first_exam/runtime"), str(SOURCE), str(ROOT / "scripts")]
import files_image
import instance_schema
from game_conditions import report_record
from game_reports import aggregate
from game_schemas import load_schema
from grade import grade
from metric_rules import validate_metrics
from game_exams import load_exam
from game_instructions import select_instruction, target, validate_target
from game_network import stage, validate
from game_registry import get_benchmark
from prepare_stardojo_assets import ASSET_IMAGE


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
            self.assertEqual(config["metadata"]["monitor_start_after"], "sim")
            self.assertEqual(config["metadata"]["agent_instructions"], {"by_type": {"coding": "instruction.md"}})
            self.assertEqual(config["agent"]["timeout_sec"], 900)
            self.assertEqual(config["verifier"]["environment_mode"], "separate")
            self.assertEqual(config["verifier"]["network_mode"], "no-network")
            self.assertEqual(load_exam(task).interface, {
                "protocol": "game-standard/2.2", "mode": "standard", "timing": "action-stepped",
                "images": True, "action_mode": "text", "action_method": "step",
                "observation_profile": "local-rgb-v3", "native_truncation": False,
            })
            self.assertIn(f'**{instance["max_steps"]} accepted commands**', (task / "instruction.md").read_text())
            self.assertNotIn(instance["env_id"], actual)
            actual.add(instance["env_id"])
        self.assertEqual(actual, set(instance_schema.CATALOG))
        self.assertEqual(len(actual), 100)
        self.assertEqual(Counter(item["difficulty"] for item in instance_schema.CATALOG.values()),
                         {"easy": 56, "medium": 27, "hard": 17})

    def test_restricted_coding_task_uses_shared_contract(self):
        self.assertEqual(get_benchmark("stardojo").contract, ROOT / "scripts/benchmark_tools/client_exam.py")
        source = next((ROOT / "game_first_exam/tasks/stardojo").glob("stardojo-crafting-01-*-standard"))
        who = target("codex")
        self.assertEqual(select_instruction(load_exam(source).config, who), ("agent_type", "instruction.md"))
        with tempfile.TemporaryDirectory() as tmp:
            task = stage(source, Path(tmp), "restricted", instruction_target=who)
            exam = load_exam(task)
            validate_target(exam, who)
            services = validate(task, exam.config)
            self.assertEqual(set(services), {"main", "sim", "rcb_monitor"})
            self.assertEqual(exam.config["agent"]["allowed_hosts"], ["sim"])
            self.assertEqual(exam.config["environment"]["network_mode"], "no-network")
            self.assertEqual(services["rcb_monitor"]["depends_on"]["sim"]["condition"], "service_healthy")
            self.assertEqual(services["main"]["depends_on"]["sim"]["condition"], "service_healthy")
            self.assertEqual(services["sim"]["environment"]["RCB_WALL_CLOCK_S"], "900")
            body = (task / "instruction.md").read_text()
            self.assertIn("Work offline", body)
            self.assertNotIn("Installing packages is not cheating", body)
            self.assertIn("time_left_s", body)
            self.assertIn("900 seconds", body)
            self.assertIn("initialization finishes before", body)
            self.assertIn("/app/output/", exam.config["artifacts"])
            self.assertIn("Do not access saves", body)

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
                sim = path.parent / "environment/sim/Dockerfile"
                verifier = path.parent / "tests/Dockerfile"
                self.assertIn(f"COPY --from={ASSET_IMAGE} /opt/stardew-assets/ /opt/stardew-assets/", sim.read_text())
                self.assertNotIn(ASSET_IMAGE, verifier.read_text())
                self.assertNotIn(ASSET_IMAGE, dockerfile.read_text())
                self.assertNotIn("RCB_STARDOJO_ASSETS", (path.parent / "environment/docker-compose.yaml").read_text())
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

    def test_big_coop_oracle_waits_and_checks_the_public_menu(self):
        task = ROOT / "game_first_exam/tasks/stardojo/stardojo-social-12-build-1-big-coop-standard"
        solution = task / "solution"
        trace = (solution / "actions.json").read_text()
        actions = json.loads(trace)
        self.assertEqual(actions[:3], ["interact 0", "wait", "choose_option 3 0 0"])
        self.assertEqual(len(actions), 30)
        self.assertEqual(json.loads((task / "tests/instance.json").read_text())["max_steps"], 30)
        script = (solution / "solve.sh").read_text().split("<<'PY'\n")[1].split("\nPY\n")[0]
        choices = ("Shop", "Upgrade House", "Construct Farm Buildings", "Leave")
        dialogue = {"type": "DialogueBox", "responses": [{"responseText": t} for t in choices]}
        carpenter = {"type": "CarpenterMenu"}
        shop = {"type": "ShopMenu"}

        def view(i, menu):
            return {"step": i, "done": i == 30, "observation": {"current_menu": menu}}

        # Each menu is the public observation after one accepted command.
        cases = {
            "missing responses": [dialogue, {"type": "DialogueBox"}],
            "wrong option": [dialogue, {"type": "DialogueBox", "responses": dialogue["responses"][::-1]}],
            "ignored selection": [dialogue, dialogue, dialogue],
            "wrong menu": [dialogue, dialogue, shop],
            "menu changed": [dialogue, dialogue, carpenter, shop],
            "full trace": [dialogue, dialogue] + [carpenter] * 8 + [dialogue] * 2
                          + [{"type": "No Menu"}] * 18,
        }
        for name, menus in cases.items():
            with self.subTest(name=name):
                client = Mock()
                client.observe.return_value = view(0, {"type": "No Menu"})
                client.step.side_effect = [view(i, menu) for i, menu in enumerate(menus, 1)]
                with patch.dict(sys.modules, {"game_client": Mock(GameClient=Mock(return_value=client))}):
                    exec(script, {"open": mock_open(read_data=trace), "print": Mock()})
                self.assertEqual([call.args for call in client.step.call_args_list],
                                 [(a, i) for i, a in enumerate(actions[:len(menus)])])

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

    def test_family_macro_requires_a_complete_plan(self):
        records = {key: report_record(case, "standard", case["initial_state_sha256"])
                   for key, case in self.cases.items()}
        rows = []
        for key, case in self.cases.items():
            success = int(case["family"] == "crafting")
            rows.append(dict(task=key, valid=True, native_metrics={"success": success},
                             success=success, steps=1))

        def group(trials):
            result, = aggregate(trials, records)["benchmarks"].values()
            return result

        complete = group(rows)
        self.assertEqual(complete["mean_primary_score"], 14 / 100)
        self.assertEqual(complete["macro_primary_score"], 1 / 5)
        self.assertIsNone(group(rows[:-1])["macro_primary_score"])
        self.assertIsNone(group([])["macro_primary_score"])
        with self.assertRaises(ValueError):
            group(rows + rows[:1])
        rows[0].update(valid=False, error_category="evidence")
        invalid = group(rows)
        self.assertEqual(invalid["evidence_errors"], 1)
        self.assertIsNone(invalid["macro_primary_score"])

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
