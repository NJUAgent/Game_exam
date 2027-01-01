"""Read-only checks shared by the standalone game exam scorers."""
from contextlib import contextmanager
import json
import math
import sys
from pathlib import Path
import tempfile

import game_instructions as instructions
import game_network
import task_conventions as tc
from game_schemas import load_contract

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from game_first_exam.runtime.episode_evidence import verify as verify_episode


def sample_count(config):
    """Harbor 0.31 writes n_samples. Never silently resolve conflicting schedules."""
    count = config.get("n_samples", config.get("n_attempts", 1))
    if (type(count) is not int or count < 1 or
            any(type(config[k]) is not int or config[k] != count
                for k in ("n_samples", "n_attempts") if k in config)):
        raise ValueError("Invalid or conflicting sample counts")
    return count


@contextmanager
def trusted_task(ref):
    """Only derive a variant from a registered source and a reproducible delivery."""
    task = tc.task_dir(ref["name"])
    instance = json.loads((task / "tests/instance.json").read_bytes())
    game = instance["benchmark"]
    if game not in ("gtagym", "openra_rl"):
        yield task
        return
    path = Path(ref["path"])
    if task.resolve() == path.resolve():
        yield task
        return
    from benchmark_tools.direct_binding import exam_digest as check_digest
    # The digest comparison binds both instance files, caps and the entire prepared tree.
    if game == "gtagym" and json.loads((path / "tests/instance.json").read_bytes()).get("renderer") == "gpu":
        from game_first_exam.benchmarks.gtagym.rendering import gpu_copy
        for backend in ("nvidia", "wsl"):
            with tempfile.TemporaryDirectory() as tmp:
                source = gpu_copy(task, tmp, backend)
                try:
                    check_digest(ref, source)
                except ValueError:
                    continue
                yield source
                return
        raise ValueError("Unrecognized renderer delivery")
    check_digest(ref, task)
    yield path


def _check_reward(trial, result, rewards):
    """Verify a scored trial against its isolated verifier and collector."""
    def read(path):
        try:
            return json.loads(path.read_bytes())
        except (OSError, ValueError) as exc:
            raise ValueError(f"{trial.name}: missing or invalid {path.name}") from exc

    saved = read(trial / "verifier/reward.json")
    if not isinstance(saved, dict) or saved != rewards:
        raise ValueError(f"{trial.name}: Harbor and independent rewards differ")
    if any(type(v) not in (int, float, bool) or (isinstance(v, float) and not math.isfinite(v))
           for v in (*rewards.values(), *saved.values())):
        raise ValueError(f"{trial.name}: non-finite or nonnumeric reward")
    if rewards.get("result_valid") == 0 or rewards.get("infra_error") or rewards.get("grader_error"):
        # Let each scorer handle voids and their replacements according to its schedule.
        return
    if rewards.get("result_valid") != 1 or result.get("reward_valid") is False:
        raise ValueError(f"{trial.name}: no valid verifier verdict")
    ref = read(trial / "lock.json")["task"]
    with trusted_task(ref) as task:
        instance = read(task / "tests/instance.json")
    data = trial / "artifacts/data"
    try:
        checked = verify_episode(data, instance)
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        raise ValueError(f"{trial.name}: invalid collected episode") from exc
    if not checked["checked"] or checked != read(trial / "verifier/episode_check.json"):
        raise ValueError(f"{trial.name}: different or unverified episode")
    final = read(data / "final.json")
    # Some benchmarks distinguish a live delivery from an on-time, independently scored delivery.
    # Only a registered contract can opt in to those public report semantics.
    if getattr(load_contract(instance["benchmark"]), "report_verdict", None) is not None:
        from game_reports import grading_issue
        problem = grading_issue(rewards, read(trial / "verifier/metrics.json"), final,
                                instance["metric_spec"]["primary"], saved,
                                benchmark=instance["benchmark"])
        if problem:
            raise ValueError(f"{trial.name}: {problem[1]}")
    elif any(rewards[k] != final.get(k) for k in ("success", "steps", "return") if k in rewards):
        raise ValueError(f"{trial.name}: reward contradicts the sealed episode")


def consistent_jobs(jobs):
    """Do not pool trials delivered under different network or observation policies."""
    jobs = list(map(Path, jobs))
    conditions = set()
    for job in jobs:
        for item in json.loads((job / "lock.json").read_bytes())["trials"]:
            cfg = tc.task_toml(Path(item["task"]["path"]))
            selection = cfg["metadata"].get(instructions.SELECTION, {})
            conditions.add((cfg["agent"]["network_mode"], selection.get("agent_type", ""),
                            selection.get("agent_id", ""), selection.get("source", "instruction.md")))
    if len(conditions) > 1:
        raise ValueError("Mixed network or instruction policies")
    for job in jobs:
        for file in job.glob("*/result.json"):
            result = json.loads(file.read_bytes())
            rewards = (result.get("verifier_result") or {}).get("rewards")
            if rewards:
                _check_reward(file.parent, result, rewards)
    return jobs


def exam_digest(ref, source=None):
    """Verify the actual lock and reconstruct the delivery from a trusted source.

    A prepared copy changes network settings and records instruction selection.
    Never accept the source hash from that copy as proof of its own contents.
    """
    name = ref["name"]
    original = tc.task_dir(name) if source is None else Path(source)
    task = Path(ref["path"])
    if name != original.name or name != task.name or not task.is_dir():
        raise ValueError(f"{name}: wrong task path")
    frozen = tc.digest(original)
    if frozen != (original / "DIGEST").read_text().strip():
        raise ValueError(f"{name}: stale source digest")
    actual = tc.digest(task)
    if actual != ref["digest"] or actual != (task / "DIGEST").read_text().strip():
        raise ValueError(f"{name}: modified task or lock")
    if actual == frozen:
        return frozen

    cfg = tc.task_toml(task)
    instructions.validate_instructions(task, cfg, prepared=True)
    record = cfg["metadata"].get(instructions.SELECTION, {})
    if record.get("exam_digest") != frozen or record.get("source") != "instruction.md":
        raise ValueError(f"{name}: wrong exam or instruction")
    who = instructions.Target(record["agent_id"] or None, record["agent_type"] or None, record["explicit_type"])
    mode = "public" if cfg["agent"]["network_mode"] == "public" else "restricted"
    with tempfile.TemporaryDirectory() as tmp:
        reconstructed = game_network.stage(original, Path(tmp), mode=mode, instruction_target=who)
        if tc.digest(reconstructed) != actual:
            raise ValueError(f"{name}: delivery differs from the trusted exam")
    return frozen
