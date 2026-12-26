"""Offline registration and isolation checks. Uses no models or private seeds."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from game_exams import load_exam
from game_instructions import target
from game_network import validate
from prepare_games import load_suite, prepare


class PogemaContract(unittest.TestCase):
    def test_coding_routes_and_private_simulator(self):
        for suite, counts in (("pogema", [16, 32]), ("pogema-regression", [4])):
            with self.subTest(suite=suite), tempfile.TemporaryDirectory() as tmp:
                index, plans = load_suite(suite)
                self.assertEqual([e.instance["num_agents"] for e in plans.values()], counts)
                for exam in plans.values():
                    self.assertEqual(exam.agent_instructions, {"by_type": {"coding": "instruction.md"}})
                    self.assertEqual(exam.instance["metric_spec"]["primary"], "ISR")
                out = prepare(index, plans, index["tasks"], Path(tmp) / "job.json",
                              network="restricted", instruction_target=target("codex"), build_images=False)
                for row in json.loads(out.read_text())["tasks"]:
                    exam = load_exam(row["path"])
                    n = exam.instance["num_agents"]
                    selected = exam.config["metadata"]["instruction_selection"]
                    self.assertEqual(selected["agent_type"], "coding")
                    self.assertEqual(exam.config["agent"]["timeout_sec"], 600)
                    self.assertEqual(exam.config["agent"]["allowed_hosts"], ["sim"])
                    self.assertFalse(exam.interface["images"])
                    self.assertEqual(exam.interface["action_method"], "step" if n == 4 else "request")
                    self.assertEqual(exam.interface["timing"], "action-stepped" if n == 4 else "practice-and-submit")
                    services = validate(exam.path, exam.config)
                    self.assertEqual(services["policy"]["networks"], ["backend"])
                    self.assertEqual(services["policy"]["cap_drop"], ["ALL"])
                    self.assertTrue(services["policy"]["read_only"])
                    for name, service in services.items():
                        if name == "sim" and n != 4:
                            self.assertIn(f"RCB_POGEMA_{n}:", service["environment"]["POGEMA_MANIFEST"])
                        else:
                            self.assertNotIn("POGEMA_MANIFEST", service.get("environment", {}))
                        if name == "main":
                            self.assertNotIn("policy_trusted", str(service["volumes"]))


if __name__ == "__main__":
    unittest.main()
