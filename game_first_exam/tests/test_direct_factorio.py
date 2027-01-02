"""Model-free controller tests, including action attribution and both quotas."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from game_first_exam.benchmarks.factorio.direct_player import play, program
from agents.direct.agent import bundle
from agents.direct.trajectory import populate
from benchmark_tools.direct_evidence import _check_seat, evidence_digest
from harbor.models.agent.context import AgentContext

CFG = dict(profile="lab-play-text", input_mode="text", model_name="deepseek/deepseek-flash",
           instruction="Build a factory", max_tokens=4096, timeout=120, controller_sha256="a" * 64)
BLOCK = "```python\nv = 7\nprint(v)\n```"


def completion(text, reason="stop"):
    return dict(text=text, model="deepseek-flash", finish_reason=reason,
                input_tokens=1, output_tokens=1, cache_tokens=0)


class ControllerTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.logs = self.root / "agent"
        self.game = Mock()
        self.game.spec.return_value = dict(observation_profile=CFG["profile"], protocol="game-standard/2.2",
                                           reset_budget=0, max_steps=64, execution_timeout_s=120, system_prompt="API")
        self.game.observe.return_value = dict(step=0, observation={}, done=False, time_left_s=3600)

    def events(self):
        return [json.loads(row) for row in (self.logs / "direct.jsonl").read_bytes().splitlines()]

    def test_bundle_has_no_engine_or_verifier(self):
        folder = self.root / "bundle"
        folder.mkdir()
        bundle(folder, "factorio", "text")
        self.assertEqual({p.name for p in folder.rglob("*.py")}, {"gen.py", "model.py", "__init__.py"})
        with self.assertRaises(ValueError):
            bundle(folder, "factorio", "image")

    def test_complete_blocks_only(self):
        self.assertEqual(program(BLOCK), "v = 7\nprint(v)")
        for bad in ("print(v)", "```python\n\n```", BLOCK + "\n" + BLOCK, BLOCK + " extra", "FINISH"):
            self.assertIsNone(program(bad))

    def test_rejections_count_as_decisions_and_native_hash_is_bound(self):
        cases = [completion(BLOCK, "length"), completion("```python\nimport math\n```"),
                 completion(BLOCK), completion("FINISH")]
        model = Mock(side_effect=cases)
        first = self.game.observe.return_value
        self.game.observe.side_effect = [first] * 3 + [dict(first, step=1)]
        self.game.status.return_value = first
        self.game.step.side_effect = [ValueError("unsupported import"), dict(step=1, done=False, result="7")]
        play(self.game, CFG, self.logs, decide=model)
        self.assertEqual([r["event"] for r in self.events()],
                         ["start", "decision", "rejected", "decision", "rejected", "decision", "accepted",
                          "decision", "end"])
        self.assertEqual(self.game.step.call_count, 2)
        self.game.step.assert_called_with("v = 7\nprint(v)", expected_step=0, request_id="decision-3")
        self.assertEqual(model.call_args.kwargs, dict(timeout=120, max_tokens=4096))
        ctx = AgentContext()
        populate(self.logs, ctx, "1.1.0")
        self.assertEqual(ctx.metadata["direct"]["accepted_actions"], 1)
        log = self.root / "artifacts/data/episode.jsonl"
        log.parent.mkdir(parents=True)
        log.write_text(json.dumps(dict(event="step", request_id="fle-1", action=sha256(program(BLOCK).encode()).hexdigest())))
        args = (self.logs, ctx.metadata, "factorio", CFG["controller_sha256"], "text", CFG["profile"],
                CFG["model_name"], self.root)
        self.assertFalse(_check_seat(*args))
        # Even a recalculated direct file digest must not disconnect the text and action.
        events = self.events()
        events[5]["text"] = BLOCK.replace("7", "8")
        (self.logs / "direct.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
        ctx.metadata["direct_evidence_sha256"] = evidence_digest(self.logs)
        with self.assertRaisesRegex(ValueError, "differs from the model"):
            _check_seat(*args)

    def test_malformed_replies_exhaust_only_model_budget(self):
        model = Mock(return_value=completion("no block"))
        play(self.game, CFG, self.logs, decide=model)
        self.assertEqual(model.call_count, 64)
        self.game.step.assert_not_called()
        self.assertEqual(self.events()[-1], dict(event="end", step=0, reason="decision_limit"))

    def test_deadline_during_generation(self):
        self.game.observe.return_value.update(time_left_s=5)
        now = [0]
        def late(*args, **kwargs):
            self.assertEqual(kwargs["timeout"], 5)
            now[0] = 5
            return completion(BLOCK)

        with patch("game_first_exam.benchmarks.factorio.direct_player.time.monotonic", side_effect=lambda: now[0]):
            play(self.game, CFG, self.logs, decide=late)
        self.game.step.assert_not_called()
        self.assertEqual(self.events()[-1]["reason"], "time_limit")

    def test_pending_step_at_cutoff_needs_matching_native_receipt(self):
        self.game.observe.return_value.update(time_left_s=2)
        now = [0]

        def admitted(*args, **kwargs):
            now[0] = 2
            raise TimeoutError

        self.game.step.side_effect = admitted
        with patch("game_first_exam.benchmarks.factorio.direct_player.time.monotonic", side_effect=lambda: now[0]):
            play(self.game, CFG, self.logs, decide=Mock(return_value=completion(BLOCK)))
        self.assertEqual(self.events()[-1]["reason"], "time_limit")
        ctx = AgentContext()
        populate(self.logs, ctx, "1.1.0")
        data = self.root / "artifacts/data"
        data.mkdir(parents=True)
        (data / "final.json").write_text(json.dumps({"reason": "time_limit"}))
        record = dict(event="step", action=sha256(program(BLOCK).encode()).hexdigest(), request_id="fle-1")
        args = (self.logs, ctx.metadata, "factorio", CFG["controller_sha256"], "text", CFG["profile"],
                CFG["model_name"], self.root)
        (data / "episode.jsonl").write_text(json.dumps(record))
        self.assertFalse(_check_seat(*args))
        (data / "episode.jsonl").write_text(json.dumps(dict(record, action="c" * 64)))
        with self.assertRaisesRegex(ValueError, "differ from the sealed"):
            _check_seat(*args)

    def test_native_goal_does_not_end_the_session(self):
        self.game.observe.side_effect = [dict(self.game.observe.return_value, step=i) for i in range(64)]
        self.game.step.side_effect = [dict(step=i, done=i == 64, reason="step_limit", native_goal=True)
                                      for i in range(1, 65)]
        model = Mock(return_value=completion(BLOCK))
        play(self.game, CFG, self.logs, decide=model)
        self.assertEqual(self.game.step.call_count, 64)
        self.assertEqual(self.events()[-1], dict(event="end", step=64, reason="step_limit"))


if __name__ == "__main__":
    unittest.main()
