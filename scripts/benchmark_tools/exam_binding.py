"""Read-only checks shared by the standalone game exam scorers."""
import json
from pathlib import Path
import tempfile

import game_instructions as instructions
import game_network
import task_conventions as tc


def sample_count(config):
    """Harbor 0.31 writes n_samples. Never silently resolve conflicting schedules."""
    count = config.get("n_samples", config.get("n_attempts", 1))
    if (type(count) is not int or count < 1 or
            any(type(config[k]) is not int or config[k] != count
                for k in ("n_samples", "n_attempts") if k in config)):
        raise ValueError("Invalid or conflicting sample counts")
    return count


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
