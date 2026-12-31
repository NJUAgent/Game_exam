# CREATE validation

## Stage 2 for suite 0.3.1

The base was main `a95d802ad086` and PR #104 at `94060dfa1d58` before these changes. The base was an ancestor of the PR. Results below use the updated frozen tasks and the episode-files 1.0.0 verifier binding.

Harbor 0.31.0 on WSL2 ran the coding route with Oracle, restricted networking and enforced resource monitoring. 4 of 4 tasks produced valid results. A separate offline Harbor regrade reproduced the reward and metric files byte for byte. Each valid trial rejected six independent changes to the collected evidence (score, action, swapped trace and each of the three required files removed in turn). Video decoding at 6 fps included the initial image plus one frame per step. The final frame was compared to the recorder PNG.

| Task | Seed | Steps | Frames | Native return | Primary | Goal |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| create-cannon-medium-i02-standard | 1 | 17 | 18 | 10.97 | 100 | yes |
| create-chain-expert-i04-standard | 3 | 14 | 15 | 14.84 | 100 | yes |
| create-push-easy-i01-standard | 0 | 13 | 14 | 11.03 | 100 | yes |
| create-seesaw-hard-i03-standard | 2 | 21 | 22 | 10.01 | 100 | yes |

All four reference configurations passed. Waiting scored zero on each task. The native checks also exercised blocked placements and ordered contacts.

The project check, common tests, Harbor integration tests and frozen-list ranking fixtures passed. The timing and fault fixtures exercise the shared service with a controlled clock. The Docker runs used normal deadlines. This review did not test a live model agent. The trusted simulator seal detects changes after collection under the host trust assumption.

```sh
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
PYTHONPATH=scripts:. python game_first_exam/tests/test_game_harbor.py
python game_first_exam/tests/check_suite_results.py create
```

## Earlier evidence

The remaining sections concern earlier suite versions. They do not certify the current verifier.

## Suite 0.3.0 on native Harbor 0.31.0 in WSL2

Oracle used the public coding interface on revision `691b1ae`. Each trial ran
with `--game-network restricted` and `RCB_LIMITS_ENFORCE=1`. Only `sim` was
allowed during play. The launcher enforced a no-network baseline before and
after play and a separate offline verifier. The isolation records identify the
`harbor-0.31.0-wsl2-loopback` policy. Each monitor was sealed without violations.

All 4 trials produced valid scores. A second Harbor job per batch used
`regrade` on sealed artifacts without an agent. Each pair of `reward.json` and
`metrics.json` files matched byte for byte. This checks grading from sealed
evidence without re-running the game. Every action sequence had contiguous steps,
unique request IDs, zero invalid actions and the reported reward sum. All MP4s
decoded at 6 fps with one initial frame plus one per submission. The decoded last
frame was compared with `replay.last.png` after lossy compression. Mean absolute
RGB error across the four comparisons ranged from 0.106 to 0.298 on a 0-255 scale.
The frozen-suite checks passed for all 48 tasks on this branch. All 57 Harbor
integration tests passed. The four scores describe reference runs only.

| Exam | Steps | Frames | Return | Primary | Stop reason | Monitor samples |
|---|---:|---:|---:|---:|---|---:|
| `create-cannon-medium-i02-standard` | 17 | 18 | 10.97 | 100 | native_terminated | 3 |
| `create-chain-expert-i04-standard` | 14 | 15 | 14.84 | 100 | native_terminated | 3 |
| `create-push-easy-i01-standard` | 13 | 14 | 11.03 | 100 | native_terminated | 3 |
| `create-seesaw-hard-i03-standard` | 21 | 22 | 10.01 | 100 | native_terminated | 3 |

## Suite 0.3.0 local checks without Docker

The four reference trajectories used the pinned Python 3.10 dependencies and upstream checkout. The [native comparison](../../tests/native_create.py) ran a second Gym instance for every seed with identical actions. Each trial compared the ordered inventory, reset and step observations, audit renders, marker and target positions, rewards, first goal and native ending. The [service test](../../tests/create_runtime.py) exercised the common Game session, checked rejection of an invalid index at step zero, matched the action trace to the reference, decoded the video and ran the verifier in a separate Python process using the sealed record and test instance. This local process test does not establish Docker isolation or Harbor compatibility for this version.

| Exam | Seed | First goal | Native end | Decoded MP4 frames | Native return | Score | Return with one blocked placement | Wait-only score |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Push | 0 | 10 | 13 | 14 | 11.03 | 100 | 11.02 | 0 |
| Cannon | 1 | 14 | 17 | 18 | 10.97 | 100 | 10.96 | 0 |
| Seesaw | 2 | 20 | 21 | 22 | 10.01 | 100 | 10.00 | 0 |
| Chain | 3 | 10 | 14 | 15 | 14.84 | 100 | 14.83 | 0 |

All twelve native comparisons passed. The four wait-only controls ended at step 7 without a goal. Each blocked-placement control replaced one wait with a repeat of the previous tool at the same position. All four still earned 100 and their returns decreased by exactly 0.01. Chain's reference completed the marker and target subgoals at steps 3 and 9. The service videos were 1024x1024 with one initial frame and one frame per accepted decision. The player received 84x84 PNGs throughout.

Branch validation passed 48/48 frozen tasks, 118 common tests and six CREATE configuration and scoring tests. The files-only OCI manifest digest was recomputed locally from the pinned source files. No image was published.

Run these checks from the repository root with the framework dependencies installed. For the two native tests, set `CREATE_DIR` to a clean checkout of the [pinned upstream commit](https://github.com/clvrai/create/tree/8d180cbdca01f4561655b889e82325a387afbeb6) and `CREATE_PYTHON` to a Python 3.10 interpreter with [the simulator requirements](../../benchmarks/create/requirements.txt) installed.

```bash
set -eu
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
python game_first_exam/tests/test_create_scoring.py
export CREATE_DIR
export CREATE_COMMIT_FILE="$(mktemp)"
git -C "$CREATE_DIR" rev-parse HEAD > "$CREATE_COMMIT_FILE"
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
"$CREATE_PYTHON" game_first_exam/tests/native_create.py
"$CREATE_PYTHON" game_first_exam/tests/create_runtime.py
```

## Harbor reproduction

The launch and regrade commands below apply to the selected source checkout.

Run from a clean checkout after preparing the dependencies described in the README. Use a new job name for each run.

```bash
python ci_checks/check-games.py
RCB_LIMITS_ENFORCE=1 harbor run --game-suite create --standard --game-network restricted -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name create-local -y
```

The explicit network flag takes precedence over shell and project defaults. The restricted launcher prepares the task before starting Harbor. To grade the same sealed evidence in a separate job, keep the prepared task directories, Docker images and source job until verification finishes. The following command does not start another player.

```bash
export RCB_LIMITS_ENFORCE=1
python - <<'PY'
import json
from pathlib import Path

job = Path("jobs/create-local").resolve()
config = json.loads((job / "config.json").read_text())
regrade = {
    "schema_version": 2,
    "source_jobs": [{"type": "local", "action": "regrade", "path": str(job)}],
    "tasks": config["tasks"],
    "environment": config["environment"],
    "retry": {"max_retries": 0},
}
(job.parent / "create-regrade.json").write_text(json.dumps(regrade))
PY
harbor run -c jobs/create-regrade.json --plugin game_network:AgentNetwork --jobs-dir jobs --job-name create-regrade -y
```

## Historical Harbor 0.31.0 results on WSL2 for suite 0.2.0

Branch suite 0.2.0. The selected 4 exams used native Harbor 0.31.0 with Docker Desktop and a separate network-disabled verifier. Resource enforcement was enabled. The Oracle used the public coding interface with no model host. Only the internal `sim` service was allowed during execution. Setup and grading had no egress.

Static checks passed for all 48 tasks in this branch. Common tests and the Harbor integration tests passed. Independent regrading used a second Harbor job with `source_jobs` set to `regrade` and the frozen task and environment configuration. We matched source trial IDs and compared reward and metrics files byte for byte. Each row below has a valid grade, a sealed monitor record without reported violations and a video with one initial frame plus one per accepted step. Scores are single reference runs. They do not estimate model performance.

| Exam | Seed | Steps | MP4 frames | Native return | Primary | End | Monitor samples |
|---|---:|---:|---:|---:|---:|---|---:|
| `create-cannon-medium-i02-standard` | 1 | 14 | 15 | 10.94 | 100 | policy_stop | 2 |
| `create-chain-expert-i04-standard` | 3 | 11 | 12 | 14.51 | 100 | policy_stop | 2 |
| `create-push-easy-i01-standard` | 0 | 11 | 12 | 11.01 | 100 | policy_stop | 2 |
| `create-seesaw-hard-i03-standard` | 2 | 30 | 31 | 10.1 | 100 | native_terminated | 2 |

These earlier runs used the former 19-entry tool inventory, 336x336 player observations, minimum placement counts and first-goal stops. Their scores and returns are not comparable with suite 0.3.0.
