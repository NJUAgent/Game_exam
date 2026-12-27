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
        final = dict(metrics=m, steps=20, terminated=False, reason="policy_stop", success=False)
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


class EndConditions(unittest.TestCase):
    def verify(self, level, events, score, reason, *, native=False, deaths=0, success=False):
        metrics = {
            "level": level,
            "milestones": events,
            "progress": score,
            "deaths": deaths,
            "checkpoints_passed": events[-1]["checkpoints"] if events else 0,
            "native_terminal": native,
            "success": int(success),
        }
        final = {"metrics": metrics, "steps": 40, "terminated": native,
                 "reason": reason, "success": success, "return": score}
        validate(final, {"level": level})

    def test_tower_section_can_finish_before_native_exit(self):
        first = dict(tick=6, deaths=0, flag=2, checkpoints=1, exit=False)
        second = dict(tick=154, deaths=0, flag=3, checkpoints=1, exit=False)
        self.verify(6, [first], 0.2, "agent_finished")
        self.verify(6, [first, second], 1.0, "policy_stop", success=True)
        with self.assertRaises(ValueError):
            self.verify(6, [first], 0.2, "policy_stop")
        with self.assertRaises(ValueError):
            self.verify(6, [first, second], 1.0, "agent_finished", success=True)

    def test_act_one_needs_native_exit(self):
        flags = [dict(tick=i, deaths=0, flag=i - 1, checkpoints=i, exit=False)
                 for i in range(1, 5)]
        exit_event = dict(tick=5, deaths=0, flag=3, checkpoints=4, exit=True)
        self.verify(1, flags, 0.5, "step_limit")
        self.verify(1, flags, 0.5, "policy_stop", deaths=1)
        self.verify(1, flags + [exit_event], 1.0, "native_terminated", native=True, success=True)
        with self.assertRaises(ValueError):
            self.verify(1, flags + [exit_event], 1.0, "policy_stop", success=True)
        with self.assertRaises(ValueError):
            self.verify(1, flags, 1.0, "time_limit")
        with self.assertRaises(ValueError):
            self.verify(1, flags, 0.5, "agent_finished", deaths=1)


if __name__ == "__main__":
    unittest.main()
