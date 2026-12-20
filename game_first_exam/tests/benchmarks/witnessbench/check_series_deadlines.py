"""Verify that the trusted service and grader agree at both sides of the step limit."""
from pathlib import Path
import json
import sys
import tempfile

root = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(root / "runtime"), str(root / "benchmarks/witnessbench")]
from adapter import Adapter
from config_schema import register_instance_schema
from grade import grade
import instance_schema
from metric_rules import validate_metrics
from server import Game


def check_limit(task, extra):
    cfg = json.loads((task / "tests/instance.json").read_text())
    actions = json.loads((task / "solution/actions.json").read_text())
    limit = cfg["max_steps"]
    attempts = ["RESET"] * (limit - len(actions) + extra) + actions
    with tempfile.TemporaryDirectory() as temp:
        game = Game.open(Adapter, cfg, None, temp)
        for i, command in enumerate(attempts[:limit]):
            reply = game.submit({"action": command, "expected_step": i, "request_id": str(i)})
            assert reply["done"] == (i == limit - 1)
        result = grade(game.final, cfg, validate_metrics)
        assert result["primary_score"] == (result["native_metrics"]["win_levels"] - extra) / result["native_metrics"]["win_levels"]
        assert result["reason"] == ("step_limit" if extra else "native_terminated")
        print(task.name, result["steps"], result["reason"], result["primary_score"])


if __name__ == "__main__":
    register_instance_schema(instance_schema)
    cases = sorted((root / "tasks/witnessbench").glob("witnessbench-series-*-standard"))
    assert cases
    for case in cases:
        check_limit(case, 0)
        check_limit(case, 1)
