# Integration check

## Stage 2 for suite 0.3.2

The base was main `a95d802ad086` and PR #107 at `7b1be08d59b0` before these changes. The base was an ancestor of the PR. Results below use the updated frozen tasks and the episode-files 1.0.0 verifier binding.

Harbor 0.31.0 on WSL2 ran the coding route with Oracle, restricted networking and enforced resource monitoring. 4 of 4 tasks produced valid results. A separate offline Harbor regrade reproduced the reward and metric files byte for byte. Each valid trial rejected six independent changes to the collected evidence (score, action, swapped trace and each of the three required files removed in turn). Video decoding at 6 fps included the initial image plus one frame per step. The final frame was compared to the recorder PNG.

| Task | Seed | Steps | Frames | Native return | Primary | Goal |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| footsies-attack-fsm-i02-standard | 1 | 18 | 19 | 1 | 100 | yes |
| footsies-five-strong-games-i04-standard | 3 | 308 | 309 | 5 | 100 | yes |
| footsies-random-fight-i01-standard | 0 | 57 | 58 | 1 | 100 | yes |
| footsies-three-opponents-i03-standard | 2 | 68 | 69 | 3 | 100 | yes |

Cold simulator builds used imageio 2.37.0 and imageio-ffmpeg 0.6.0. The reference won all scheduled games. Passive controls won none, including a timeout draw. Hidden-opponent and series formats are reported separately.

The project check, common tests, Harbor integration tests and frozen-list ranking fixtures passed. The timing and fault fixtures exercise the shared service with a controlled clock. The Docker runs used normal deadlines. This review did not test a live model agent. The trusted simulator seal detects changes after collection under the host trust assumption.

```sh
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
PYTHONPATH=scripts:. python game_first_exam/tests/test_game_harbor.py
python game_first_exam/tests/check_suite_results.py footsies
```

## Earlier evidence

The remaining sections concern earlier suite versions. They do not certify the current verifier.

## Restricted Oracle verification on WSL2

Branch suite 0.3.1. The selected 4 exams used native Harbor 0.31.0 with Docker Desktop and a separate network-disabled verifier. Resource enforcement was enabled. The Oracle used the public coding interface with no model host. Only the internal `sim` service was allowed during execution. Setup and grading had no egress.

Run from a clean checkout after preparing the dependencies described in the README. Use a new job name for each run.

```bash
python ci_checks/check-games.py
RCB_LIMITS_ENFORCE=1 harbor run --game-suite footsies --standard --game-network restricted -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name footsies-local -y
```

The explicit network flag takes precedence over shell and project defaults. The restricted launcher prepares the task before starting Harbor. To grade the same sealed evidence in a separate job, keep the prepared task directories, Docker images and source job until verification finishes. The following command does not start another player.

```bash
export RCB_LIMITS_ENFORCE=1
python - <<'PY'
import json
from pathlib import Path

job = Path("jobs/footsies-local").resolve()
config = json.loads((job / "config.json").read_text())
regrade = {
    "schema_version": 2,
    "source_jobs": [{"type": "local", "action": "regrade", "path": str(job)}],
    "tasks": config["tasks"],
    "environment": config["environment"],
    "retry": {"max_retries": 0},
}
(job.parent / "footsies-regrade.json").write_text(json.dumps(regrade))
PY
harbor run -c jobs/footsies-regrade.json --plugin game_network:AgentNetwork --jobs-dir jobs --job-name footsies-regrade -y
```

Static checks passed for all 48 tasks in this branch. Common tests and the Harbor integration tests passed. Independent regrading used a second Harbor job with `source_jobs` set to `regrade` and the frozen task and environment configuration. We matched source trial IDs and compared reward and metrics files byte for byte. Each row below has a valid grade, a sealed monitor record without reported violations and a video with one initial frame plus one per accepted step. Scores are single reference runs. They do not estimate model performance.

| Exam | Seed | Steps | MP4 frames | Native return | Primary | End | Monitor samples |
|---|---:|---:|---:|---:|---:|---|---:|
| `footsies-attack-fsm-i02-standard` | 1 | 18 | 19 | 1 | 100 | native_terminated | 2 |
| `footsies-five-strong-games-i04-standard` | 3 | 308 | 309 | 5 | 100 | native_terminated | 3 |
| `footsies-random-fight-i01-standard` | 0 | 57 | 58 | 1 | 100 | native_terminated | 3 |
| `footsies-three-opponents-i03-standard` | 2 | 68 | 69 | 3 | 100 | native_terminated | 3 |

The sim build pins imageio 2.37.0 and imageio-ffmpeg 0.6.0. The video column counts decoded frames from the resulting simulator recordings. The historical Compose check below predates the WSL2 compatibility fix.

## Suite 0.3.0 verification

Random Fight, seed 0. Rebuilt the simulator and checked `imageio==2.37.0` and `imageio-ffmpeg==0.6.0` inside the running service. The monitor started 3.71 seconds after the simulator container. One unknown command was rejected without advancing the game. A 57-step control sequence then won with native rewards +1 and −1 and a verified score of 100. The video decoded to 58 frames.

The second native C environment received identical joint actions on both losing and winning runs. The four winning runs below used local action sequences and were checked by the metric validator. Only the Random Fight entry above is a separate Compose run in this batch.

| Task | Accepted steps | Wins | Native P1 / P2 return | Score |
|---|---:|---:|---|---:|
| Random Fight | 57 | 1/1 | +1 / −1 | 100 |
| Attack FSM | 18 | 1/1 | +1 / −1 | 100 |
| Three Opponents | 68 | 3/3 | +3 / −3 | 100 |
| Five Strong Games | 308 | 5/5 | +5 / −5 | 100 |

## Earlier offline coding check

Random Fight, seed 0. Repeating `forward_attack` produced a native loss in 29 steps and 0.54 service seconds. P1 earned −1 and P2 earned +1. The primary score was 0, with a valid result. The MP4 decoded to 30 frames. The monitor started 3.05 seconds after the simulator container.

The [engine source](https://github.com/como-research/FootsiesGym/tree/f0c36a81686b409a427e05ced0098ed5c65b78ad) identifies the core. Its Python package version is 1.1.0. The installed `footsies-gym==1.2.0` wheel adds the single-game C fight-state API. The eight C source assets and the rule bot matched the source archive. The image compiles the library during build and probes `imageio==2.37.0` and `imageio-ffmpeg==0.6.0`. The 800 × 480 video is a schematic rendering. It is unavailable to the player. The adapter applies six native actions with frame skip 4 and delay 8. Frozen opponents and series scoring are exam rules.

[Native comparison](../../tests/native_footsies.py) duplicated each joint input into a second C environment. Reset observations, per-step features, info, both rewards and both ending flags matched on all four tasks. Constant `forward_attack` took 29, 4000, 8016 and 145 steps across the 1, 1, 3 and 5 duel schedules. Positive calibrations are listed above. The independent verifier recomputes native zero-sum totals and exam success from completed duels.

## Evidence checks

On the isolated coding run, the accepted sequence matched the step events. Adding the reward increments in order reproduced the final return and the independent grade. Rejected commands were logged separately and produced no video frame. The monitor found no violations. No paid model or interactive agent was run.

The shared report aggregator was checked with the calibration rows. Removing a task or marking a trial as an environment fault suppressed the full macro. An empty report had no observed score. Duplicate attempts were rejected and different observation profiles formed separate groups. The four positive calibration rows produced a macro of 100. This checks the scoring path and does not measure agent performance.

## Scope

- Merged `NJUAgent/main` at `a95d802`. The registry uses the shared client contract. Each task selects `coding`. Agent rationale and aggregation are in the [benchmark README](README.md).
- `python ci_checks/check-games.py` passed for 48 tasks. All 120 common and scoring tests and all 57 tests in `test_game_harbor.py` passed under the respective test environment and Harbor 0.31.0.
- The minimal run used a restricted staging copy, a Docker internal bridge with no default route, the task health check and the Python client in main. Compose supplied the main image, log volume and process. Monitor and main depended on simulator readiness. The monitor sealed before simulator collection. A separate verifier ran with `--network none`. The step-event count matched the final record, the initial frame plus one frame per submission decoded successfully, and `recording.json` reported no error. Resource enforcement was on. The verifier reported a valid live grade, monitor present and no violations.
- Harbor 0.31.0 was retried with restricted networking and an offline calibration controller. The native Harbor restricted launcher was blocked before trial execution on Docker Desktop with WSL2 kernel `6.6.87.2`. Harbor's kernel probe requires `CONFIG_NFT_FIB_INET`, absent here. No unrestricted fallback was used. The Compose run cannot establish that Harbor job results and artifacts agree. Model and privilege-trajectory review were outside this round.
