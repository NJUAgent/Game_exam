"""One-time points for live milestones and no credit for false landings."""
import unittest
from pathlib import Path
from runpy import run_path
from unittest.mock import patch
import types


root = Path(__file__).resolve().parents[1] / "benchmarks/vex3"
schema = types.ModuleType("instance_schema")
schema.__dict__.update(run_path(str(root / "instance_schema.py")))
with patch.dict("sys.modules", {"instance_schema": schema}):
    validate = run_path(str(root / "metric_rules.py"))["validate_metrics"]


class Milestones(unittest.TestCase):
    def record(self, events, score):
        m = dict(level=5, progress=score, milestones=events, deaths=1, checkpoints_passed=0,
                 native_terminal=False, success=0)
        final = dict(metrics=m, steps=20, terminated=True, success=False)
        final["return"] = score
        validate(final, {"level": 5})

    def test_credit_before_death(self):
        self.record([], 0)
        hit = dict(x=890, y=240, vy=0, state="1", tick=19, deaths=0, checkpoints=0, flag=None, exit=False)
        self.record([hit], 0.2)
        for changes in (dict(deaths=1), dict(state="2"), dict(vy=2), dict(x=1100), dict(y=190), dict(tick=90)):
            with self.assertRaises(ValueError):
                self.record([dict(hit, **changes)], 0.2)
        with self.assertRaises(ValueError):
            self.record([hit], 1)
        with self.assertRaises(ValueError):
            self.record([hit, dict(hit, tick=20)], 0.5)

    def test_weight_totals(self):
        self.assertEqual(len(schema.POINTS), 5)
        for weights in schema.POINTS.values():
            self.assertEqual(sum(weights), 100)
