"""Extend the exam's locked delivery checks for alternative player views."""
import json
from pathlib import Path
import tempfile

from benchmark_tools import exam_binding
import game_instructions as instructions
import game_network
import task_conventions as tc

_DIRECT = {"agents.direct.agent:DirectModelAgent", "collab_direct:PairedDirect"}
_TYPES = {"direct_llm", "direct_vlm"}


def model_matches(agent, actual):
    """Harbor may save a qualified name or the model ID with a provider."""
    expected = agent.get("model_name")
    if not expected:
        return not actual.get("name")
    provider, sep, name = expected.partition("/")
    return (actual.get("name") in (expected, name if sep else expected)
            and (not sep or agent.get("skip_model_parsing") or actual.get("provider") in (None, provider)))


def executed_as(agent, info):
    return (agent.get("import_path") in _DIRECT and info.get("name") == "direct-model"
            and bool(agent.get("model_name")) and model_matches(agent, info.get("model_info") or {}))


def _matches_delivery(agent, selection):
    identifier = agent.get("import_path") or agent.get("name")
    if selection.get("agent_type") not in _TYPES and identifier not in _DIRECT:
        return False
    if (identifier not in _DIRECT or agent.get("import_path") != identifier
            or selection.get("agent_id") != identifier):
        raise ValueError("Locked player differs from prepared instruction")
    who = instructions.target(identifier, kwargs=agent.get("kwargs"))
    if not who.binding or who.agent_type != selection.get("agent_type"):
        raise ValueError("Locked player differs from prepared instruction")
    return True


def consistent_jobs(jobs):
    """Keep the shared network, independent reward and episode checks on every path."""
    jobs = exam_binding.consistent_jobs(jobs)
    for job in jobs:
        direct = False
        for item in json.loads((job / "lock.json").read_bytes())["trials"]:
            cfg = tc.task_toml(Path(item["task"]["path"]))
            selection = cfg["metadata"].get(instructions.SELECTION, {})
            direct |= _matches_delivery(item.get("agent", {}), selection)
        if not direct:
            continue
        for file in job.glob("*/result.json"):
            result = json.loads(file.read_bytes())
            rewards = (result.get("verifier_result") or {}).get("rewards") or {}
            if not rewards.get("result_valid") or rewards.get("infra_error") or rewards.get("grader_error"):
                continue
            agent = json.loads((file.parent / "lock.json").read_bytes())["agent"]
            actual = (result.get("config") or {}).get("agent") or {}
            if (actual.get("import_path") != agent.get("import_path")
                    or not executed_as(agent, result.get("agent_info") or {})):
                raise ValueError(f"{file.parent.name}: executed player or model differs from lock")
    return jobs


def exam_digest(ref, source=None):
    """Rebuild a dedicated view from the frozen source before accepting its lock."""
    path = Path(ref["path"])
    cfg = tc.task_toml(path)
    record = cfg["metadata"].get(instructions.SELECTION, {})
    if record.get("agent_type") not in _TYPES:
        return exam_binding.exam_digest(ref, source)
    original = tc.task_dir(ref["name"]) if source is None else Path(source)
    frozen = tc.digest(original)
    if (original.name != ref["name"] or frozen != (original / "DIGEST").read_text().strip()
            or record.get("exam_digest") != frozen or record.get("agent_id") not in _DIRECT):
        raise ValueError(f"{ref['name']}: wrong exam or player")
    instructions.validate_instructions(path, cfg, prepared=True)
    who = instructions.Target(record["agent_id"], record["agent_type"], record["explicit_type"])
    if (not who.binding or record["source"] == instructions.DEFAULT or
            instructions.select_instruction(tc.task_toml(original), who) != (record["selected_by"], record["source"])):
        raise ValueError(f"{ref['name']}: wrong instruction")
    mode = "public" if cfg["agent"]["network_mode"] == "public" else "restricted"
    with tempfile.TemporaryDirectory() as tmp:
        rebuilt = game_network.stage(original, Path(tmp), mode=mode, instruction_target=who)
        if tc.digest(rebuilt) != ref["digest"]:
            raise ValueError(f"{ref['name']}: delivery differs from the trusted exam")
        # Use the standard checker for both DIGEST files, the actual bytes, name and lock.
        exam_binding.exam_digest(ref, rebuilt)
    return frozen
