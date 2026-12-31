"""Host-side delivery and sample-count regression tests. No model or Docker."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from benchmark_tools.exam_binding import consistent_jobs, exam_digest, sample_count
from game_instructions import target
from game_network import stage
import task_conventions as tc


class ExamBindingTest(unittest.TestCase):

    def test_invalid_reward_evidence(self):
        # Reject a missing file, a mismatched reward, a non-finite value and a missing episode.
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp)
            trial = job / "trial"
            (trial / "verifier").mkdir(parents=True)
            ref = {"task": {"name": "minihack-room-i01-standard"}}
            (job / "lock.json").write_text('{"trials":[]}')
            (trial / "lock.json").write_text(json.dumps(ref))
            reward_file = trial / "verifier/reward.json"
            for saved, score in [(None, 1), (0, 1), (float("inf"), float("inf")), (1, 1)]:
                with self.subTest(saved=saved):
                    if saved is not None:
                        reward_file.write_text(json.dumps({"result_valid": 1, "success": saved}))
                    result = {"verifier_result": {"rewards": {"result_valid": 1, "success": score}}}
                    (trial / "result.json").write_text(json.dumps(result))
                    with self.assertRaises(ValueError):
                        consistent_jobs([job])

    def test_counts(self):
        self.assertEqual(sample_count({}), 1)
        self.assertEqual(sample_count({"n_samples": 3}), 3)
        self.assertEqual(sample_count({"n_attempts": 3}), 3)
        for bad in ({"n_samples": 3, "n_attempts": 1}, {"n_samples": 0}, {"n_samples": True}):
            with self.assertRaises(ValueError):
                sample_count(bad)

    def test_reconstruct_delivery(self):
        source = tc.task_dir("minihack-room-i01-standard")
        with tempfile.TemporaryDirectory() as tmp:
            jobs = []
            for policy in ("public", "restricted"):
                job = Path(tmp) / policy
                job.mkdir()
                jobs.append(job)
                copy = stage(source, job / "tasks", mode=policy, instruction_target=target("codex"))
                ref = dict(path=str(copy), name=copy.name, digest=tc.digest(copy))
                self.assertEqual(exam_digest(ref), tc.digest(source))
                (job / "lock.json").write_text(json.dumps({"trials": [{"task": ref}]}))
            with self.assertRaises(ValueError):
                consistent_jobs(jobs)
            # A forged lock and matching local DIGEST are not proof of origin.
            check = copy / "tests/test.sh"
            check.write_text(check.read_text() + "\n# mutated\n")
            ref["digest"] = tc.digest(copy)
            (copy / "DIGEST").write_text(ref["digest"] + "\n")
            with self.assertRaises(ValueError):
                exam_digest(ref)


if __name__ == "__main__":
    unittest.main()
