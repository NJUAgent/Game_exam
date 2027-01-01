"""Shared evidence checks for the isolated verifier and the offline suite scorer."""
import json
from pathlib import Path

from grade import grade
from metric_rules import finite, validate_metrics


def check_episode(path, final):
    """Link the sealed native decision log to the ordered service transcript."""
    metrics = final["metrics"]
    start = {"event": "start", "instance_sha256": final["instance_sha256"]}
    steps = rejected = 0
    seen = set()
    handoff = ended = False
    with path.open(encoding="utf-8") as stream:
        if json.loads(stream.readline()) != start:
            raise ValueError("wrong episode start")
        for line in stream:
            event = json.loads(line)
            if ended or not isinstance(event, dict):
                raise ValueError("invalid event after terminal record")
            if event.get("event") == "final":
                if event != {"event": "final", **final}:
                    raise ValueError("episode disagrees with sealed final")
                ended = True
                continue
            if type(event.get("step")) is not int:
                raise ValueError("missing integer step number")
            if event.get("event") == "settlement":
                if (handoff or not metrics["settlement_steps"] or steps != metrics["agent_steps"]
                        or event.get("step") != steps or event.get("reason") != metrics["control_end"]
                        or event.get("base_health") != metrics["health_at_handoff"]):
                    raise ValueError("inconsistent handoff")
                handoff = True
                continue
            if not handoff and event == {"event": "request_rejected", "category": "invalid_action", "step": steps}:
                rejected += 1
                continue
            rid = event.get("request_id")
            if (event.get("event") != "step" or event["step"] != steps + 1 or steps >= final["steps"]
                    or handoff != (steps >= metrics["agent_steps"]) or not isinstance(rid, str)
                    or not 1 <= len(rid) <= 80 or rid in seen):
                raise ValueError("invalid step order, handoff or request ID")
            action, _, _, _, _, reward, state = metrics["decisions"][steps]
            if (event.get("action") != action or event.get("state_sha256") != state
                    or not finite(event.get("reward")) or event["reward"] != reward):
                raise ValueError("step differs from native evidence")
            seen.add(rid)
            steps += 1
    if not ended or steps != final["steps"] or rejected != final["invalid_actions"]:
        raise ValueError("incomplete episode")


def verify(final, instance, episode):
    report = grade(final, instance, validate_metrics)
    if not report["result_valid"]:
        return report
    check_episode(episode, final)
    return report


def rewards_for(report):
    rewards = {k: v for k, v in report.items() if isinstance(v, (int, float))}
    if not report["result_valid"]:
        return rewards
    m = report["native_metrics"]
    rewards.update(native_episode_completed=1, exam_score=report["primary_score"],
                   native_return=m["native_return"], base_health=m["base_health"],
                   agent_steps=m["agent_steps"], settlement_steps=m["settlement_steps"],
                   settlement_fraction=m["settlement_steps"] / m["native_decisions"],
                   health_at_handoff=m["health_at_handoff"], wave_reached=m["wave_reached"],
                   total_waves=m["total_waves"], game_seconds=m["game_seconds"],
                   simulator_time_limit=int(m["control_end"] == "time_limit"))
    if m["native_counted_actions"]:
        rewards["valid_action_rate"] = 1 - m["native_invalid_actions"] / m["native_counted_actions"]
    return rewards


def main(data=Path("/data"), tests=Path("/tests"), output=Path("/logs/verifier")):
    try:
        report = verify(json.loads((data / "final.json").read_bytes()),
                        json.loads((tests / "instance.json").read_bytes()), data / "episode.jsonl")
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        report = {"success": 0.0, "infra_error": 1, "result_valid": False,
                  "error_category": "evidence", "error": str(exc)}
    output.mkdir(parents=True, exist_ok=True)
    (output / "metrics.json").write_text(json.dumps(report, allow_nan=False))
    (output / "reward.json").write_text(json.dumps(rewards_for(report), allow_nan=False))
    if not report["result_valid"]:
        raise SystemExit("no valid TowerMind result")


if __name__ == "__main__":
    main()
