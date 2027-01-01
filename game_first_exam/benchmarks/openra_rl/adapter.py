"""A private evaluation step executes exactly one native match."""
from pathlib import Path

from config_schema import ADAPTER_VERSION, validate_instance
from contracts import Transition
from encoding import state_hash
from instance_schema import CAPABILITIES


class ExamAdapter:
    """Each trusted step runs one native episode with a fresh callback process."""

    def __init__(self, instance, assets):
        from instance_schema import schedule_hash
        from evaluate import connect
        import program
        validate_instance(instance)
        self.instance = instance
        self._state = schedule_hash(instance["native"])
        self._rows = []
        self._metrics = None
        self.path = Path(assets) / "results.jsonl"
        self._matches = program.run(instance["native"], connect, Path(assets))

    def use_live(self, connect):
        """Choose the callback transport once, before the first native match."""
        import program
        if self._rows:
            raise ValueError("Cannot change players during an exam")
        self._matches.close()
        self._matches = program.run(self.instance["native"], connect, self.path.parent)

    def spec(self):
        return {"adapter_version": ADAPTER_VERSION, "capabilities": CAPABILITIES,
                "action_schema": {"type": "string", "enum": ["evaluate"]}}

    def observe(self):
        return {"completed": len(self._rows), "episodes": self.instance["max_steps"]}

    def step(self, action):
        import hashlib
        import json
        from evaluate import programs
        from metric_rules import grade_rows
        if action != "evaluate":
            raise ValueError("Expected the next scheduled match")
        row = next(self._matches)
        row["program_sha256"], = programs
        if row["program_sha256"] != self.receipt:
            raise ValueError("The execution worker received a different submission")
        with self.path.open("a" if self._rows else "x") as f:
            print(json.dumps(row, allow_nan=False), file=f)
        self._rows.append(row)
        self._state = state_hash((self._state, row))
        done = len(self._rows) == self.instance["max_steps"]
        if done:
            # Require exact schedule exhaustion.
            if next(self._matches, None) is not None:
                raise ValueError("Unexpected extra match")
            self._metrics = grade_rows(self.instance, self._rows)
            self._metrics["evidence_sha256"] = hashlib.sha256(self.path.read_bytes()).hexdigest()
        return Transition(self._metrics["exam_score"] if done else 0.0, terminated=done)

    def fingerprint(self):
        return self._state

    def frame(self):
        # The verifier renders the native recordings after scoring.
        return None

    def success(self):
        return self._metrics["wins"] == self.instance["max_steps"]

    def metrics(self):
        return dict(self._metrics)

    def close(self):
        self._matches.close()
