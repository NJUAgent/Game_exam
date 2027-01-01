"""Bind a simulator's completed event stream to the separate verifier.

The trusted collector runs after collection.ready. This detects an incomplete or
mixed transfer. It is not authentication of a hostile simulator. Rendering stays
optional and cannot affect a score.
"""
import hashlib
import json
import math
from pathlib import Path
import re
import sys

SEAL = "episode.seal.json"


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def binding(data):
    return {name: digest(data / name) for name in ("episode.jsonl", "final.json")}


def seal(data):
    report = binding(data)
    target = data / SEAL
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(report, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(target)


def check_stream(path, final):
    """Check every accepted action, including automatic settlement decisions."""
    seen = set()
    steps = rejected = 0
    total = 0.0
    ended = False
    handoff = None
    with path.open(encoding="utf-8") as stream:
        first = json.loads(stream.readline())
        if first != {"event": "start", "instance_sha256": final["instance_sha256"]}:
            raise ValueError("episode starts with a different instance")
        for line in stream:
            item = json.loads(line)
            if ended or not isinstance(item, dict):
                raise ValueError("unexpected event after final or malformed event")
            kind = item.get("event")
            if kind == "final":
                if item != {"event": "final", **final}:
                    raise ValueError("episode and final verdict differ")
                ended = True
                continue
            if type(item.get("step")) is not int:
                raise ValueError("missing integer step")
            if kind == "request_rejected" and item["step"] == steps and item.get("category") == "invalid_action":
                rejected += 1
                continue
            if kind == "settlement" and item["step"] == steps and handoff is None:
                if item.get("reason") not in ("agent_finished", "time_limit"):
                    raise ValueError("wrong settlement reason")
                handoff = (steps, item["reason"])
                continue
            if kind != "step" or item["step"] != steps + 1:
                raise ValueError("missing, unexpected or reordered step")
            rid = item.get("request_id")
            reward = item.get("reward")
            if (not isinstance(rid, str) or not 1 <= len(rid) <= 80 or rid in seen
                    or not isinstance(item.get("action"), str) or not item["action"]
                    or type(reward) not in (int, float) or not math.isfinite(reward)
                    or not re.fullmatch("[a-f0-9]{64}", item.get("state_sha256", ""))):
                raise ValueError(f"invalid or duplicate request at step {steps + 1}")
            seen.add(rid)
            steps += 1
            total += reward
    if (not ended or steps != final["steps"] or rejected != final["invalid_actions"]
            or not math.isfinite(total) or total != final["return"]):
        raise ValueError("incomplete episode or inconsistent totals")
    metrics = final["metrics"]
    if handoff is not None:
        if (handoff != (metrics.get("agent_steps"), metrics.get("control_end"))
                or metrics.get("settlement_steps") != steps - handoff[0]):
            raise ValueError("settlement and control boundary differ")
    elif metrics.get("settlement_steps", 0):
        raise ValueError("missing control handoff")
    return steps


def verify(data, instance):
    bound = binding(data)
    if json.loads((data / SEAL).read_bytes()) != bound:
        raise ValueError("evidence changed since collection")
    final = json.loads((data / "final.json").read_bytes())
    encoded = json.dumps(instance, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    if final["instance_sha256"] != hashlib.sha256(encoded).hexdigest():
        raise ValueError("wrong frozen instance")
    # Preserve the shared grader's original diagnosis for a failed engine.
    if final.get("result_valid") is not True:
        return {"checked": False, "binding": bound}
    steps = check_stream(data / "episode.jsonl", final)
    return {"checked": True, "steps": steps, "binding": bound}


def main(operation):
    data = Path("/data")
    if operation == "seal":
        seal(data)
        return
    if operation != "verify":
        raise ValueError("expected seal or verify")
    out = Path("/logs/verifier")
    out.mkdir(parents=True, exist_ok=True)
    try:
        result = verify(data, json.loads(Path("/tests/instance.json").read_bytes()))
    except (ValueError, TypeError, OSError, KeyError, OverflowError) as exc:
        problem = dict(result_valid=False, success=0, infra_error=1)
        (out / "reward.json").write_text(json.dumps(problem) + "\n")
        (out / "metrics.json").write_text(json.dumps(dict(problem, error_category="evidence", error=str(exc))) + "\n")
        raise SystemExit(f"invalid episode evidence: {exc}") from exc
    (out / "episode_check.json").write_text(json.dumps(result, sort_keys=True) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
