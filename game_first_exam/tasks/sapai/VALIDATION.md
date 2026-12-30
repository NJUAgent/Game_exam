# Integration check

## Stage 2 for suite 0.2.1

The base was main `a95d802ad086` and PR #108 at `a1af72bc241f` before these changes. The base was an ancestor of the PR. Results below use the updated frozen tasks and the episode-files 1.0.0 verifier binding.

Harbor 0.31.0 on WSL2 ran the coding route with Oracle, restricted networking and enforced resource monitoring. 4 of 4 tasks produced valid results. A separate offline Harbor regrade reproduced the reward and metric files byte for byte. Each valid trial rejected six independent changes to the collected evidence (score, action, swapped trace and each of the three required files removed in turn). Video decoding at 6 fps included the initial image plus one frame per step. The final frame was compared to the recorder PNG.

| Task | Seed | Steps | Frames | Native return | Primary | Goal |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| sapai-arena-10wins-i03-standard | 2 | 37 | 38 | 4 | 0 | no |
| sapai-arena-5wins-i02-standard | 1 | 46 | 47 | 1.7 | 0 | no |
| sapai-multi-seed-10wins-i04-standard | 3 | 273 | 274 | 59.9 | 0 | no |
| sapai-team-building-i01-standard | 0 | 5 | 6 | 0.1 | 100 | yes |

Team Building passed. The three longer arena reference attempts scored zero. The native comparison covered all four tasks. Scoring fixtures exercise positive thresholds and near misses. They do not establish attainability of the longer objectives.

Separate native quality checks used the same frozen game seeds. A control ending each turn scored zero on all four tasks. A public-state controller bought pets by attack, health and species bonuses, fed strong pets and chose between legal upgrades. With decision RNG seed 0 it cleared Team Building in 4 steps, Arena 10 in 75 and all five multi-seed runs in 401. With decision RNG seed 1 it cleared Arena 5 in 65 steps. Each example passed the metric validator. These selected calibration samples demonstrate reachability. They do not replace the Oracle results above.

The project check, common tests, Harbor integration tests and frozen-list ranking fixtures passed. The timing and fault fixtures exercise the shared service with a controlled clock. The Docker runs used normal deadlines. This review did not test a live model agent. The trusted simulator seal detects changes after collection under the host trust assumption.

```sh
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
PYTHONPATH=scripts:. python game_first_exam/tests/test_game_harbor.py
python game_first_exam/tests/check_suite_results.py sapai
```

## Earlier evidence

The remaining sections concern earlier suite versions. They do not certify the current verifier.

## Restricted Oracle verification on WSL2

Branch suite 0.2.0. The selected 4 exams used native Harbor 0.31.0 with Docker Desktop and a separate network-disabled verifier. Resource enforcement was enabled. The Oracle used the public coding interface with no model host. Only the internal `sim` service was allowed during execution. Setup and grading had no egress.

Run from a clean checkout after preparing the dependencies described in the README. Use a new job name for each run.

```bash
python ci_checks/check-games.py
RCB_LIMITS_ENFORCE=1 harbor run --game-suite sapai --standard --game-network restricted -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name sapai-local -y
```

The explicit network flag takes precedence over shell and project defaults. The restricted launcher prepares the task before starting Harbor. To grade the same sealed evidence in a separate job, keep the prepared task directories, Docker images and source job until verification finishes. The following command does not start another player.

```bash
export RCB_LIMITS_ENFORCE=1
python - <<'PY'
import json
from pathlib import Path

job = Path("jobs/sapai-local").resolve()
config = json.loads((job / "config.json").read_text())
regrade = {
    "schema_version": 2,
    "source_jobs": [{"type": "local", "action": "regrade", "path": str(job)}],
    "tasks": config["tasks"],
    "environment": config["environment"],
    "retry": {"max_retries": 0},
}
(job.parent / "sapai-regrade.json").write_text(json.dumps(regrade))
PY
harbor run -c jobs/sapai-regrade.json --plugin game_network:AgentNetwork --jobs-dir jobs --job-name sapai-regrade -y
```

Static checks passed for all 48 tasks in this branch. Common tests and the Harbor integration tests passed. Independent regrading used a second Harbor job with `source_jobs` set to `regrade` and the frozen task and environment configuration. We matched source trial IDs and compared reward and metrics files byte for byte. Each row below has a valid grade, a sealed monitor record without reported violations and a video with one initial frame plus one per accepted step. Scores are single reference runs. They do not estimate model performance.

| Exam | Seed | Steps | MP4 frames | Native return | Primary | End | Monitor samples |
|---|---:|---:|---:|---:|---:|---|---:|
| `sapai-arena-10wins-i03-standard` | 2 | 37 | 38 | 4 | 0 | policy_stop | 3 |
| `sapai-arena-5wins-i02-standard` | 1 | 46 | 47 | 1.7 | 0 | native_terminated | 3 |
| `sapai-multi-seed-10wins-i04-standard` | 3 | 273 | 274 | 59.9 | 0 | native_terminated | 5 |
| `sapai-team-building-i01-standard` | 0 | 5 | 6 | 0.1 | 100 | policy_stop | 2 |

The Oracle is a deterministic public baseline. An unsuccessful arena run that reaches an ordinary game end is a valid zero.
