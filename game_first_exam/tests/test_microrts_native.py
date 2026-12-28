"""Replay the frozen MicroRTS solutions with a new JVM for each match."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "tasks/microrts"


def verify_native(task):
    sys.path[:0] = [str(ROOT / "runtime"), str(ROOT / "benchmarks/microrts")]
    from adapter import Adapter
    from metric_rules import validate_metrics

    instance = json.loads((task / "tests/instance.json").read_text())
    commands = json.loads((task / "solution/actions.json").read_text())
    game = Adapter(instance)
    try:
        initial = game.fingerprint()
        assert initial == instance["initial_state_sha256"]
        assert game.observe()["action_mask"]
        assert game.frame().shape == (640, 640, 3)
        assert game.fingerprint() == initial
        total = 0.0
        for index, command in enumerate(commands, start=1):
            transition = game.step(command)
            total += transition.reward
            if transition.terminated or transition.truncated:
                break
        assert index == len(commands) and transition.terminated and game.success()
        validate_metrics({"metrics": game.metrics(), "return": total, "steps": index,
                          "terminated": transition.terminated, "success": game.success()}, instance)
    finally:
        game.close()


class MicroRTSNativeTests(unittest.TestCase):
    def test_frozen_native_solutions(self):
        for descriptor in sorted(TASKS.glob("*/task.toml")):
            with self.subTest(task=descriptor.parent.name):
                subprocess.run([sys.executable, __file__, descriptor.parent.name], check=True)


if __name__ == "__main__":
    if len(sys.argv) == 2 and (TASKS / sys.argv[1]).is_dir():
        verify_native(TASKS / sys.argv[1])
    else:
        unittest.main()
