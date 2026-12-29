"""Harbor evidence for the programming phase. Match points are evaluated separately."""
from hashlib import sha256
import json
from pathlib import Path

import game_network
from game_evidence import finished_job, network_record, read_job, read_result, require_finished_trial
from game_reports import output_collected
from game_first_exam.runtime.controller_submission import read_controller


class AuthorEvidence:
    async def on_job_start(self, job):
        self.job = Path(job.job_dir).resolve()
        self.records = {}
        game_network.phase_records.set((self.job, self.records))
        self.host = game_network.inferred_model_host(job.config.agents[0])

    async def on_job_end(self, job_result):
        game_network.phase_records.set(None)
        (self.job / "author-network.json").write_text(json.dumps({
            "trials": self.records, "inference_host": self.host,
        }, indent=2) + "\n")


def verified_controller(job, task, agent):
    """Honor Harbor's reward_valid, including a graded controller saved before timeout."""
    finished = finished_job(job, 1)
    config, _, attempts = read_job(job)
    (name, plan), = attempts.items()
    trial = job / name
    path = trial / "result.json"
    result, issue = read_result(path, json.loads(path.read_bytes()), plan)
    require_finished_trial(result, str(finished.id))
    if (issue or not output_collected(trial) or plan.task.path != task or config.n_concurrent_trials != 1
            or plan.agent.name != agent["name"] or plan.agent.model_name != agent.get("model_name")):
        raise ValueError(f"Unverified Harbor programming trial: {path}: {issue}")
    network = json.loads((job / "author-network.json").read_bytes())
    policy = network_record(plan, network["trials"][name], inference_host=network["inference_host"],
                            require_isolation=True)
    if not policy or policy["unknown_model_hosts"]:
        raise ValueError(f"Missing or inconsistent programming isolation: {path}")
    rewards = result.verifier_result.rewards
    if (rewards != json.loads((trial / "verifier/reward.json").read_bytes())
            or rewards.get("infra_error") != 0 or rewards.get("resource_monitor_missing") != 0
            or rewards.get("resource_step_error") or rewards.get("submission_valid") not in (0, 1)
            or rewards.get("success") != rewards["submission_valid"]):
        raise ValueError(f"Incomplete programming verdict: {path}")
    relative = str(path.relative_to(job.parent.parent))
    if not rewards["submission_valid"]:
        return None, relative
    source = trial / "artifacts/app/output/controller.py"
    data = read_controller(source)
    if sha256(data).hexdigest() != (trial / "verifier/controller.sha256").read_text().strip():
        raise ValueError(f"Controller digest differs from the verifier: {path}")
    return data, relative
