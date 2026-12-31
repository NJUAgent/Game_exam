"""Run the standard verifier and retain the original numeric OpenTTD reward fields."""
import json
from pathlib import Path

from grade import grade
from metric_rules import validate_metrics


def main():
    output = Path("/logs/verifier")
    output.mkdir(parents=True, exist_ok=True)
    try:
        final = json.loads(Path("/data/final.json").read_bytes())
        instance = json.loads(Path("/tests/instance.json").read_bytes())
        result = grade(final, instance, validate_metrics)
        if not result["result_valid"]:
            raise ValueError("Invalid simulation")
        rewards = {**result["native_metrics"], "result_valid": 1, "infra_error": 0,
                   "steps": result["steps"], "return": result["return"],
                   "primary_score": result["primary_score"]}
    except Exception as exc:
        (output / "reward.json").write_text('{"success":0,"infra_error":1,"result_valid":0}')
        raise SystemExit(f"Railway verification failed: {exc}") from exc
    (output / "metrics.json").write_text(json.dumps(result, allow_nan=False))
    (output / "reward.json").write_text(json.dumps(rewards, allow_nan=False))
    (output / "reward.txt").write_text(str(result["success"]) + "\n")


if __name__ == "__main__":
    main()
