"""Validate a sealed standard episode before invoking the native metric grader."""
import hashlib
import json
import math
from pathlib import Path


def verify(data):
    # The simulator writes this fixed two-file manifest after collection.ready.
    # Never interpret paths supplied by the manifest or by an agent.
    final_bytes = (data / "final.json").read_bytes()
    final = json.loads(final_bytes)
    expected = (data / "episode.sha256").read_text()
    trace_hash = hashlib.sha256()
    steps = rejected = 0
    reward = 0.0
    requests = set()
    fault = closed = False
    with (data / "episode.jsonl").open("rb") as trace:
        first = trace.readline()
        trace_hash.update(first)
        if json.loads(first) != {"event": "start", "instance_sha256": final["instance_sha256"]}:
            raise ValueError("episode belongs to another instance")
        for line in trace:
            trace_hash.update(line)
            event = json.loads(line)
            kind = event["event"]
            if closed or (fault and kind != "final"):
                raise ValueError("event after closure")
            if kind == "final":
                if event != {"event": "final", **final}:
                    raise ValueError("terminal event differs from final.json")
                closed = True
            elif kind == "environment_error":
                fault = True
            elif kind == "request_rejected":
                if event["step"] != steps or event["category"] != "invalid_action":
                    raise ValueError("invalid rejection")
                rejected += 1
            elif kind == "step":
                steps += 1
                rid, delta = event["request_id"], event["reward"]
                if (type(event["step"]) is not int or event["step"] != steps
                        or not isinstance(rid, str) or not 1 <= len(rid) <= 80 or rid in requests
                        or not isinstance(event["action"], str) or not event["action"]
                        or type(delta) not in (int, float) or not math.isfinite(delta)):
                    raise ValueError("invalid step or duplicate request")
                requests.add(rid)
                reward += delta
            else:
                raise ValueError("unknown event")
    manifest = (f"{hashlib.sha256(final_bytes).hexdigest()}  final.json\n"
                f"{trace_hash.hexdigest()}  episode.jsonl\n")
    if expected != manifest or not closed or fault != (final["reason"] == "environment_error"):
        raise ValueError("missing or inconsistent simulator seal")
    # A failed transition can increment the counter before it produces a reward.
    # Preserve its original environment attribution in grade.py.
    if not fault and (steps != final["steps"] or rejected != final["invalid_actions"]
                      or reward != final["return"]):
        raise ValueError("episode accounting differs from final.json")


if __name__ == "__main__":
    try:
        verify(Path("/data"))
    except (OSError, TypeError, ValueError, KeyError, OverflowError) as exc:
        output = Path("/logs/verifier")
        metrics = {"success": 0.0, "infra_error": 1, "result_valid": False,
                   "error_category": "evidence", "error": str(exc)}
        (output / "metrics.json").write_text(json.dumps(metrics) + "\n")
        (output / "reward.json").write_text('{"success":0,"infra_error":1,"result_valid":false}\n')
        raise SystemExit("invalid sealed game episode") from exc
