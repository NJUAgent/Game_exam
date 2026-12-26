"""Public Exam routing, before any Docker or model execution."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from game_conditions import group_keys, report_record
from game_instructions import target, validate_target
from game_instances import validate_instance
from game_network import stage
from game_preflight import validate_task


class ConquestContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exams = [validate_task(None, task) for task in
                     sorted((ROOT / "game_first_exam/tasks/conquest").glob("conquest-*"))]

    def test_coding_route_and_network(self):
        self.assertEqual({exam.family for exam in self.exams}, {"smoke", "championship"})
        for exam in self.exams:
            self.assertEqual(exam.interface, dict(mode="standard", protocol="conquest-bot/2.0",
                action_method="save", action_mode="file", timing="wall-clock-development",
                observation_profile="full-map-v1", images=False, native_truncation=True))
            for agent, key, value in (
                ("agents.direct.agent:DirectModelAgent", "input_mode", "text"),
                ("agents.direct.agent:DirectModelAgent", "input_mode", "image"),
                ("agents.cua.agent:CUAAgent", "interface", "canvas"),
                ("agents.cua.viewer:ViewerAgent", "interface", "canvas"),
            ):
                with self.assertRaises(ValueError):
                    validate_target(exam, target(agent, kwargs={key: value}))
            with TemporaryDirectory() as tmp:
                task = stage(exam.path, Path(tmp), "restricted", instruction_target=target("codex"))
                config = validate_task(None, task, prepared=True).config
                self.assertEqual(config["agent"]["allowed_hosts"], ["sim"])
                self.assertEqual(config["environment"]["network_mode"], "no-network")
                self.assertEqual(config["metadata"]["instruction_selection"]["agent_type"], "coding")
                text = (task / "instruction.md").read_text()
                for term in ("Work offline", "1800 seconds", "/app/output/bot.js", "attack/transfer",
                             "--opponent-file", "scheduled games", "100 rounds"):
                    self.assertIn(term, text)
                for term in ("Network access is open", "/tests/", "solution/solve.sh", "practice_bot.js",
                             *map(str, exam.instance["official_seeds"])):
                    self.assertNotIn(term, text)

    def test_reject_incompatible_profiles(self):
        for exam in self.exams:
            instance = exam.instance
            for overrides in (dict(development_s=1801), dict(entrants=3), dict(official_seeds=[0]),
                              dict(capabilities=dict(instance["capabilities"], images=True))):
                with self.assertRaises(ValueError):
                    validate_instance(dict(instance, **overrides))

    def test_diagnostics_are_separate(self):
        records = {e.name: report_record(e.instance, e.mode, None) for e in self.exams}
        self.assertEqual(set(dict(group_keys(records)).values()),
                         {"conquest@family=smoke", "conquest@family=championship"})


if __name__ == "__main__":
    unittest.main()
