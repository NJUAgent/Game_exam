"""Validate trusted terminal evidence inside the isolated verifier."""
import re

from config_schema import mapping


def validate_metrics(final, instance):
    m = final["metrics"]
    mapping(m, {"task_id", "score_100", "rounds", "rejections", "outcome", "final_state_sha256",
                "renderer", "renderer_name"})
    name = m["renderer_name"]
    mode = m["renderer"]
    if (mode != instance["renderer"] or not isinstance(name, str)
            or (mode == "cpu" and not re.search("swiftshader", name, re.I))
            or (mode == "gpu" and (not re.search("nvidia", name, re.I)
                                   or re.search("swiftshader|llvmpipe|software", name, re.I)))):
        raise ValueError("GTAGym rendering evidence differs from the frozen instance")
    if m["task_id"] != instance["task_id"]:
        raise ValueError("wrong GTAVBench task")
    if any(type(m[k]) is not int or m[k] < 0 for k in ("rounds", "rejections", "score_100")):
        raise ValueError("invalid GTAVBench counts or score")
    n, outcome, limit = m["rounds"], m["outcome"], instance["max_steps"]
    if n + m["rejections"] != final["steps"] or not 0 <= final["steps"] <= limit:
        raise ValueError("inconsistent GTAVBench step counts")
    digest = m["final_state_sha256"]
    if (not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest)
            or (n == 0) != (digest == instance["initial_state_sha256"])):
        raise ValueError("invalid native state fingerprint")
    if outcome not in ("success", "failure", "round_limit", "active") or (n == 0 and outcome != "active"):
        raise ValueError("invalid native outcome")
    terminal = outcome in ("success", "failure")
    truncated = outcome == "round_limit"
    won = outcome == "success"
    if (final["terminated"] is not terminal or final["truncated"] is not truncated
            or terminal != (final["reason"] == "native_terminated")
            or truncated != (final["reason"] == "native_truncated")
            or (truncated and n != limit) or (outcome == "active" and n >= limit)):
        raise ValueError("GTAVBench terminal flags or limits disagree")
    if (final["success"] is not won or final["return"] != float(won)
            or m["score_100"] != 100 * int(won)):
        raise ValueError("only native task completion earns credit")
