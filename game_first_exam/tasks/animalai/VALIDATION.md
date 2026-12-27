# Integration check

## Restricted Oracle verification on WSL2

Branch suite 0.2.0. The selected 4 exams used native Harbor 0.31.0 with Docker Desktop and a separate network-disabled verifier. Resource enforcement was enabled. The Oracle used the public coding interface with no model host. Only the internal `sim` service was allowed during execution. Setup and grading had no egress.

Run from a clean checkout after preparing the dependencies described in the README. Use a new job name for each run.

```bash
python ci_checks/check-games.py
RCB_LIMITS_ENFORCE=1 harbor run --game-suite animalai --standard --game-network restricted -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name animalai-local -y
```

The explicit network flag takes precedence over shell and project defaults. The restricted launcher prepares the task before starting Harbor. To grade the same sealed evidence in a separate job, keep the prepared task directories, Docker images and source job until verification finishes. The following command does not start another player.

```bash
export RCB_LIMITS_ENFORCE=1
python - <<'PY'
import json
from pathlib import Path

job = Path("jobs/animalai-local").resolve()
config = json.loads((job / "config.json").read_text())
regrade = {
    "schema_version": 2,
    "source_jobs": [{"type": "local", "action": "regrade", "path": str(job)}],
    "tasks": config["tasks"],
    "environment": config["environment"],
    "retry": {"max_retries": 0},
}
(job.parent / "animalai-regrade.json").write_text(json.dumps(regrade))
PY
harbor run -c jobs/animalai-regrade.json --plugin game_network:AgentNetwork --jobs-dir jobs --job-name animalai-regrade -y
```

Static checks passed for all 48 tasks in this branch. Common tests and the Harbor integration tests passed. Independent regrading used a second Harbor job with `source_jobs` set to `regrade` and the frozen task and environment configuration. We matched source trial IDs and compared reward and metrics files byte for byte. Each row below has a valid grade, a sealed monitor record without reported violations and a video with one initial frame plus one per accepted step. Scores are single reference runs. They do not estimate model performance.

| Exam | Seed | Steps | MP4 frames | Native return | Primary | End | Monitor samples |
|---|---:|---:|---:|---:|---:|---|---:|
| `animalai-button-expert-i04-standard` | 3 | 13 | 14 | 0.99748 | 100 | native_terminated | 2 |
| `animalai-detour-hard-i03-standard` | 2 | 444 | 445 | 0.9458 | 100 | native_terminated | 7 |
| `animalai-goal-easy-i01-standard` | 0 | 17 | 18 | 0.99704 | 100 | native_terminated | 3 |
| `animalai-ramp-medium-i02-standard` | 1 | 15 | 16 | 0.99728 | 100 | native_terminated | 2 |

Unity runs under Xvfb in the simulator. A second network-disabled native comparison on the final task sources matched all four trajectories, with identical images and a maximum ray difference of 0.00001749 on Button. The simulator health check gates the monitor and the coding environment.
