# Integration check

## Restricted Oracle verification on WSL2

Branch suite 0.4.0. The selected 5 exams used native Harbor 0.31.0 with Docker Desktop and a separate network-disabled verifier. Resource enforcement was enabled. The Oracle used the public coding interface with no model host. Only the internal `sim` service was allowed during execution. Setup and grading had no egress.

Run from a clean checkout after preparing the dependencies described in the README. Use a new job name for each run.

```bash
python ci_checks/check-games.py
RCB_LIMITS_ENFORCE=1 harbor run --game-suite pokerl --standard --game-network restricted -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name pokerl-local -y
```

The explicit network flag takes precedence over shell and project defaults. The restricted launcher prepares the task before starting Harbor. To grade the same sealed evidence in a separate job, keep the prepared task directories, Docker images and source job until verification finishes. The following command does not start another player.

```bash
export RCB_LIMITS_ENFORCE=1
python - <<'PY'
import json
from pathlib import Path

job = Path("jobs/pokerl-local").resolve()
config = json.loads((job / "config.json").read_text())
regrade = {
    "schema_version": 2,
    "source_jobs": [{"type": "local", "action": "regrade", "path": str(job)}],
    "tasks": config["tasks"],
    "environment": config["environment"],
    "retry": {"max_retries": 0},
}
(job.parent / "pokerl-regrade.json").write_text(json.dumps(regrade))
PY
harbor run -c jobs/pokerl-regrade.json --plugin game_network:AgentNetwork --jobs-dir jobs --job-name pokerl-regrade -y
```

Static checks passed for all 49 tasks in this branch. Common tests and the Harbor integration tests passed. Independent regrading used a second Harbor job with `source_jobs` set to `regrade` and the frozen task and environment configuration. We matched source trial IDs and compared reward and metrics files byte for byte. Each row below has a valid grade, a sealed monitor record without reported violations and a video with one initial frame plus one per accepted step. Scores are single reference runs. They do not estimate model performance.

| Exam | Seed | Steps | MP4 frames | Native return | Primary | End | Monitor samples |
|---|---:|---:|---:|---:|---:|---|---:|
| `pokerl-house-exit-i01-standard` | 0 | 70 | 71 | 55.3 | 100 | native_terminated | 3 |
| `pokerl-reach-viridian-i01-standard` | 0 | 659 | 660 | 331.997 | 100 | policy_stop | 3 |
| `pokerl-rival-battle-i02-standard` | 1 | 810 | 811 | 241.8 | 100 | policy_stop | 4 |
| `pokerl-starter-sweep-i04-standard` | 3 | 6544 | 6545 | -18846 | 100 | policy_stop | 10 |
| `pokerl-story-run-i03-standard` | 2 | 2021 | 2022 | -5732.03 | 100 | policy_stop | 5 |

The run uses the locally prepared ROM image. This release restores stock input timing and all observation channels. The rival task now allows 1000 native decisions because the winning native control took 810. Do not aggregate scores from previous timing profiles.
