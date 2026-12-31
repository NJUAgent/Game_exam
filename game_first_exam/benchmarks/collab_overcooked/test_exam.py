"""Local Collab-Overcooked scoring and delivery regressions. Run with the Harbor test environment."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"), str(HERE)]
import task_conventions as tc

TASK = tc.task_dir("collab-overcooked-mashed-broccoli-and-bean-patty-i01-standard")
INSTANCE = json.loads((TASK / "tests/instance.json").read_bytes())


class ExamTest(unittest.TestCase):

    def test_kitchen_return_and_deadline_in_game_records(self):
        from game_reports import grading_issue
        from verify import checked_result
        from unittest.mock import patch

        for offset in (-1, 0, 1):
            with self.subTest(offset=offset):
                steps = INSTANCE["native"]["delivery_step"] + offset
                live = dict(delivered=1, kitchen_steps=steps, oven_plate_steps=[])
                final = {"success": True, "steps": steps, "return": 1.0, "terminated": True,
                         "env_id": INSTANCE["env_id"], "metrics": live}
                status = dict(steps=steps, delivered=1, on_time=int(offset <= 0),
                              native_episode_completed=1, reason="native_terminated", native_sha256="test")
                native = dict(SR=float(offset <= 0), PC=0.5, native_PC=0.5, IC=0.0, RC=0.0)
                score = native["SR"] * 70 + 15
                verdict = {"steps": steps, "return": 1.0, "infra_error": 0, "native_metrics": live.copy(),
                           "primary_score": score, "result_valid": True}
                with patch("verify.grade", return_value=verdict):
                    rw, metrics = checked_result(INSTANCE, final, status, [], native)
                self.assertEqual(rw["return"], 1)
                self.assertEqual(rw["primary_score"], score)

                def issue(w, f):
                    return grading_issue(w, metrics, f, "exam_score", w, benchmark=INSTANCE["benchmark"])

                self.assertIsNone(issue(rw, final))
                self.assertIsNotNone(issue({**rw, "return": 0}, final))
                self.assertIsNotNone(issue({**rw, "late": int(offset <= 0)}, final))
                self.assertIsNotNone(issue(rw, {**final, "metrics": {**live, "delivered": 0}}))

    def test_missing_kitchen_record_is_not_a_valid_zero(self):
        from verify import main
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            with self.assertRaises(FileNotFoundError):
                main(TASK / "tests", output, output, output)
            reward = json.loads((output / "reward.json").read_text())
            self.assertEqual(reward["infra_error"], 1)
            self.assertIs(reward["result_valid"], False)
            self.assertNotIn("exam_score", reward)

    def test_only_registered_roles_follow_the_single_host_policy(self):
        from game_network import controlled_roles, stage, validate_compose
        from game_offline import SIDECAR, topology, validate_rendered
        roles = controlled_roles(TASK)
        self.assertEqual(roles, {"chef", "assistant", "similarity"})
        with tempfile.TemporaryDirectory() as tmp:
            copy = stage(TASK, Path(tmp), mode="restricted")
            text = (copy / "environment/docker-compose.yaml").read_text()
            spec = validate_compose(text, roles)
            self.assertNotIn("networks", spec["chef"])
            self.assertEqual(spec["sim"]["networks"], ["default"])
            with self.assertRaises(ValueError):
                validate_compose(text)
            expected = topology(spec, True, roles)
            for role in roles | {"main"}:
                self.assertEqual(expected[role], ["harbor"])
            self.assertEqual(expected["sim"], ["default"])
            self.assertEqual(expected[SIDECAR], ["default", "model"])
            self.assertEqual(expected["rcb_monitor"], [])
            from game_network import PRIVATE
            images = {key: "sha256:" + "3" * 64 for key in expected}
            rendered = {"networks": {"default": PRIVATE, "model": {}}, "services": {}}
            for key, links in expected.items():
                svc = {"image": images[key], "pull_policy": "never"}
                if links == ["harbor"]:
                    svc.update(network_mode="service:" + SIDECAR, cap_drop=["NET_RAW"])
                elif not links:
                    svc["network_mode"] = "none"
                else:
                    svc["networks"] = dict.fromkeys(links)
                rendered["services"][key] = svc
            validate_rendered(rendered, images, True, roles)
            rendered["services"]["chef"]["network_mode"] = "host"
            with self.assertRaises(ValueError):
                validate_rendered(rendered, images, True, roles)

    def test_preflight_checks_both_role_images(self):
        from unittest.mock import patch
        from harbor.models.job.config import JobConfig
        from contract import check_clients
        from run_pair import pair
        config = json.loads((ROOT / "configs/harbor/codex-deepseek.json").read_bytes())
        images = dict(chef="chef-image", assistant="assistant-image", main="coordinator")
        with self.assertRaises(ValueError):
            check_clients(JobConfig(**config), images)
        job = JobConfig(**pair(config))
        with patch("game_offline.docker", return_value="codex-cli 0.167.1") as run:
            check_clients(job, images)
        self.assertEqual({call.args[-2] for call in run.call_args_list}, {"chef-image", "assistant-image"})
        self.assertEqual(job.agents[0].import_path, "collab_codex:PairedCodex")

    def test_inclusive_delivery_deadline(self):
        from verify import evidence_for
        cfg = INSTANCE["native"]
        order = cfg["order"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            log = root / "raw" / "gpt-4o" / order / "experiment_1.json"
            log.parent.mkdir(parents=True)
            for offset in (-1, 0, 1):
                steps = cfg["delivery_step"] + offset
                content = [dict(timestamp=i, order_list=[order], actions=["wait", "wait"])
                           for i in range(steps)]
                log.write_text(json.dumps(dict(total_action_list=[[], []], content=content, total_score=1,
                                                total_timestamp=list(range(steps)), total_order_finished=[order])))
                (root / "native.sha256").write_text(hashlib.sha256(log.read_bytes()).hexdigest())
                metrics = dict(kitchen_steps=steps, delivered=1, oven_plate_steps=[])
                final = {"steps": steps, "metrics": metrics, "terminated": True, "return": 1, "success": True}
                _, status, _ = evidence_for(INSTANCE, final, root, root, "gpt-4o")
                self.assertEqual(status["on_time"], int(offset <= 0))


if __name__ == "__main__":
    unittest.main()
