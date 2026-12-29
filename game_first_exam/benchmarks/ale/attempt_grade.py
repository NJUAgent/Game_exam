"""Verify each trusted episode and score the best of up to three submissions."""
import hashlib
import json
from pathlib import Path

from config_schema import validate_instance
from grade import grade
from instance_schema import EVALUATION, EXTRA_AGENT_SERVICES
from metric_rules import validate_metrics
from submit import ATTEMPTS


def check_trace(directory, final):
    """Cross-check live counters; the verifier does not replay untrusted code."""
    steps, reward, sealed = 0, 0.0, False
    with (directory / "sim/episode.jsonl").open() as stream:
        if json.loads(stream.readline()) != {"event": "start", "instance_sha256": final["instance_sha256"]}:
            raise ValueError("incorrect attempt start")
        for line in stream:
            event = json.loads(line)
            if sealed:
                raise ValueError("events after attempt final")
            if event["event"] == "step":
                steps += 1
                reward += event["reward"]
                if event["step"] != steps:
                    raise ValueError("nonsequential attempt steps")
            elif event["event"] == "final":
                sealed = event == {"event": "final", **final}
                if not sealed:
                    raise ValueError("attempt trace disagrees with final")
            elif event["event"] != "request_rejected":
                raise ValueError("unexpected attempt event")
    if not sealed or steps != final["steps"] or reward != final["return"]:
        raise ValueError("incomplete attempt trace")


def evaluate(data, instance):
    validate_instance(instance)
    manifest = json.loads((data / "best-of-three.json").read_text())
    if manifest["evaluation"] != EVALUATION:
        raise ValueError("unexpected evaluation")
    attempts = manifest["attempts"]
    if not isinstance(attempts, list) or len(attempts) > ATTEMPTS:
        raise ValueError("invalid attempt count")
    folders = {f"attempt-{n + 1}" for n in range(len(attempts))}
    if {entry.name for entry in (data / "attempts").iterdir()} != folders:
        raise ValueError("attempt directory set differs from manifest")
    selected = json.loads((data / "final.json").read_bytes())
    rounds = []
    for number, attempt in enumerate(attempts, 1):
        if (type(attempt["attempt"]) is not int or attempt["attempt"] != number or attempt.get("error")
                or attempt["worker"] != EXTRA_AGENT_SERVICES[number - 1]):
            raise ValueError(f"attempt {number} has no verified result")
        directory = data / "attempts" / f"attempt-{number}"
        if json.loads((directory / "attempt.json").read_bytes()) != attempt:
            raise ValueError("attempt record mismatch")
        digest = hashlib.sha256((directory / "controller.py").read_bytes()).hexdigest()
        if digest != attempt["controller_sha256"]:
            raise ValueError(f"attempt {number} controller digest mismatch")
        final = json.loads((directory / "sim/final.json").read_text())
        result = grade(final, instance, validate_metrics)
        check_trace(directory, final)
        if (result["infra_error"] or result != json.loads((directory / "result.json").read_bytes())
                or result["primary_score"] != attempt["primary_score"]
                or result["return"] != attempt["native_return"] or result["steps"] != attempt["steps"]
                or result["reason"] != attempt["reason"]):
            raise ValueError(f"attempt {number} score mismatch")
        rounds.append((result, final))
    if rounds:
        winner = max(range(len(rounds)), key=lambda index: rounds[index][0]["primary_score"])
        if manifest["best_attempt"] != winner + 1 or selected != rounds[winner][1]:
            raise ValueError("selected attempt mismatch")
        return {**rounds[winner][0], "attempts": len(rounds), "best_attempt": winner + 1,
                "first_success": rounds[0][0]["success"]}
    metric = instance["metric_spec"]["primary"]
    encoded = json.dumps(instance, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    native = {metric: 0.0, "target_fraction": 0.0, "native_return": 0.0}
    if manifest["best_attempt"] is not None or selected != {
        "reason": "no_submission", "instance_sha256": hashlib.sha256(encoded).hexdigest(),
        "steps": 0, "return": 0.0, "success": False, "metrics": native,
    }:
        raise ValueError("invalid no-submission evidence")
    return {"success": 0.0, "return": 0.0, "steps": 0, "result_valid": True, "infra_error": 0,
            "reason": "no_submission", "primary_metric": metric, "primary_score": 0.0,
            "native_metrics": native, "attempts": 0, "first_success": 0.0}


def main():
    output = Path("/logs/verifier")
    output.mkdir(parents=True, exist_ok=True)
    try:
        result = evaluate(Path("/data"), json.loads(Path("/tests/instance.json").read_text()))
    except (OSError, ValueError, KeyError, TypeError, AssertionError) as error:
        result = {"success": 0.0, "infra_error": 1, "result_valid": False,
                  "error_category": "evidence", "error": str(error)}
    (output / "metrics.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    (output / "reward.json").write_text(json.dumps({
        key: value for key, value in result.items() if isinstance(value, (int, float))
    }, indent=2, allow_nan=False) + "\n")
    if result["infra_error"]:
        raise SystemExit("missing or inconsistent trusted attempt evidence")
    (output / "reward.txt").write_text(str(result["success"]) + "\n")


if __name__ == "__main__":
    main()
