# Integration check

## Stage 2 for suite 0.5.3

The base was main `a95d802ad086` and PR #105 at `2dcfa3987c4b` before these changes. The base was an ancestor of the PR. Results below use the updated frozen tasks and the episode-files 1.0.0 verifier binding.

Harbor 0.31.0 on WSL2 ran the coding route with Oracle, restricted networking and enforced resource monitoring. 4 of 4 tasks produced valid results. A separate offline Harbor regrade reproduced the reward and metric files byte for byte. Each valid trial rejected six independent changes to the collected evidence (score, action, swapped trace and each of the three required files removed in turn). Video decoding at 6 fps included the initial image plus one frame per step. The final frame was compared to the recorder PNG.

| Task | Seed | Steps | Frames | Native return | Primary | Goal |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| evogym-catcher-medium-i02-standard | 1 | 198 | 199 | 0.64908875 | 100 | yes |
| evogym-climber-expert-i04-standard | 3 | 143 | 144 | 1.2161016 | 100 | yes |
| evogym-platformjumper-hard-i03-standard | 2 | 719 | 720 | 2.1528122 | 100 | yes |
| evogym-walker-easy-i01-standard | 0 | 307 | 308 | 0.15045791 | 100 | yes |

All four active controls passed. The 32 passive controls (constant, static alternating and single impulse) all failed, including Catcher and Climber. The simulator used init and a status health check. All four environment setups finished before agent execution and took less than 60 seconds each.

The project check, common tests, Harbor integration tests and frozen-list ranking fixtures passed. The timing and fault fixtures exercise the shared service with a controlled clock. The Docker runs used normal deadlines. This review did not test a live model agent. The trusted simulator seal detects changes after collection under the host trust assumption.

```sh
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
PYTHONPATH=scripts:. python game_first_exam/tests/test_game_harbor.py
python game_first_exam/tests/check_suite_results.py evogym
```

## Earlier evidence

The remaining sections concern earlier suite versions. They do not certify the current verifier.

## Restricted Oracle verification on WSL2

Branch suite 0.5.2. The selected 4 exams used native Harbor 0.31.0 with Docker Desktop and a separate network-disabled verifier. Resource enforcement was enabled. The Oracle used the public coding interface with no model host. Only the internal `sim` service was allowed during execution. Setup and grading had no egress.

Run from a clean checkout after preparing the dependencies described in the README. Use a new job name for each run.

```bash
python ci_checks/check-games.py
RCB_LIMITS_ENFORCE=1 harbor run --game-suite evogym --standard --game-network restricted -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name evogym-local -y
```

The explicit network flag takes precedence over shell and project defaults. The restricted launcher prepares the task before starting Harbor. To grade the same sealed evidence in a separate job, keep the prepared task directories, Docker images and source job until verification finishes. The following command does not start another player.

```bash
export RCB_LIMITS_ENFORCE=1
python - <<'PY'
import json
from pathlib import Path

job = Path("jobs/evogym-local").resolve()
config = json.loads((job / "config.json").read_text())
regrade = {
    "schema_version": 2,
    "source_jobs": [{"type": "local", "action": "regrade", "path": str(job)}],
    "tasks": config["tasks"],
    "environment": config["environment"],
    "retry": {"max_retries": 0},
}
(job.parent / "evogym-regrade.json").write_text(json.dumps(regrade))
PY
harbor run -c jobs/evogym-regrade.json --plugin game_network:AgentNetwork --jobs-dir jobs --job-name evogym-regrade -y
```

Static checks passed for all 48 tasks in this branch. Common tests and the Harbor integration tests passed. Independent regrading used a second Harbor job with `source_jobs` set to `regrade` and the frozen task and environment configuration. We matched source trial IDs and compared reward and metrics files byte for byte. Each row below has a valid grade, a sealed monitor record without reported violations and a video with one initial frame plus one per accepted step. Scores are single reference runs. They do not estimate model performance.

| Exam | Seed | Steps | MP4 frames | Native return | Primary | End | Monitor samples |
|---|---:|---:|---:|---:|---:|---|---:|
| `evogym-catcher-medium-i02-standard` | 1 | 198 | 199 | 0.649089 | 100 | policy_stop | 6 |
| `evogym-climber-expert-i04-standard` | 3 | 143 | 144 | 1.2161 | 100 | policy_stop | 4 |
| `evogym-platformjumper-hard-i03-standard` | 2 | 719 | 720 | 2.15281 | 100 | policy_stop | 12 |
| `evogym-walker-easy-i01-standard` | 0 | 307 | 308 | 0.150458 | 100 | policy_stop | 7 |

The simulator uses an init process. The monitor and main wait for the simulator health check before the first observation. The new result distinguishes a completed exam objective from a native failure or truncation. The earlier Compose measurements below describe previous versions. The two-engine regression compared each frame of the four active trajectories and the fixed and single-impulse controls. Only the active runs passed. No task changes the per-step native reward.

## Suite 0.5.2 end reasons

`python ci_checks/check-games.py` passed 48/48 on the branch including the four EvoGym exams. `python game_first_exam/tests/test_evogym_scoring.py` passed all 11 tests. Cases include a final-step hold coincident with native truncation, neither native flag at the exam budget, simultaneous native termination and truncation, and an altered end reason.

An offline transition comparison exercised all 16 combinations of objective completion, native termination, native truncation and exam budget exhaustion against the preceding adapter. Stop decisions, success and returns agreed in all 16 cases. Only the source of the stop changed. The four control traces are identical to 0.5.1. The earlier native and passive-control measurements below refer to their original suites.

## Suite 0.5.0 verification

Catcher, seed 1, Python client in offline Compose. The simulator ran with `init: true`, Xvfb and a live server PID. The monitor started 6.23 seconds after simulator container creation, following successful health checks. A short vector and an out-of-range vector both returned `invalid_action` at step zero. The initial state remained unchanged. The next 198 actions passed with a return of 0.649089 and a primary score of 100. The video decoded to 199 frames. The observation lengths for Walker, Catcher, PlatformJumper and Climber were 26, 87, 46 and 82. Native EvoGym did not declare a playback FPS. The service records at 6 fps without changing physics.

The 414 files under `evogym/` present in the pinned upstream tree matched the local source comparison after line-ending normalization. The service uses the packaged 2.0.0 engine. The native simulator identifies itself as v2.2.5. These are separate version strings.

## Earlier offline coding check

Walker, seed 0. A fixed control sequence completed 307 submissions in 7.32 service seconds. The live return was 0.15045791 and the primary score was 100. The MP4 decoded to 308 frames. The monitor started 2.95 seconds after the simulator container. The simulator ran with an init process, Xvfb and a working server. Only the health check hit `GET /status` before first use.

The pinned [EvoGym engine](https://github.com/EvolutionGym/evogym/tree/f63c649c688adda1accad5f86731aad96606388a) is installed as `evogym==2.0.0`. The adapter fixes the body, seed and objective. Each submitted vector advances the unmodified environment once. Early objective termination is an exam rule. The audit video uses EvoViewer at 600 × 300. The agent sees numeric state only.

[Native comparison](../../tests/native_evogym.py) ran in the sim image with network disabled. A second gym instance received the same seed and actions. Initial arrays, step observations, robot and package positions, reward, termination and truncation matched through each run. The calibration runs passed at 307, 198, 719 and 143 steps in exam order. With all targets set to 1.0 all four tasks timed out.

## Catcher regression in suite 0.4.0

The drop still uses seed 1 and the original 400-step time limit. The old platform passed at step 165 without moving. The new tray must travel right before impact. The package and obstacles, native reward and native step frequency are unchanged.

| Control | Steps | Native return | Independent score | Decoded frames |
|---|---:|---:|---:|---:|
| Move right, then stabilize | 198 | 0.649089 | 100 | 199 |
| Constant 1.1 | 400 | −4.431730 | 0 | 401 |

Both trials used the isolated coding interface and collection procedure below. The successful approach crossed the height gate at step 125 with robot x = 2.813 m. The final uninterrupted hold ran from step 149 through 198. The final package COM was (2.940, 0.549) m. Both live grades were valid and both videos had one initial frame plus one per action.

In the native comparison the four constant controls 0.6, 1.0, 1.1 and 1.6 all missed. Separate simulator checks also failed for motion in the wrong direction and insufficient travel. [Scoring tests](../../tests/test_evogym_scoring.py) use synthetic geometry for late arrival, loss of support, dropping to the floor and recovering, native failure and altered samples.

## Passive control checks for suite 0.4.0

All three tasks used the frozen instance and the pinned native simulator with networking disabled. Each run went to native termination, truncation or exam completion. The metric validator checked every result.

| Task | Fixed vectors | Single impulse or short prefix | Passes | Furthest COM reached in these probes | Required COM |
|---|---:|---:|---:|---|---|
| Walker | 241 | 13 | 0 / 254 | x = 0.2894 m | x ≥ 0.40 m |
| PlatformJumper | 157 | 13 | 0 / 170 | x = 0.4592 m | x ≥ 2.35 m plus crossing and landing |
| Climber | 91 | 13 | 0 / 104 | y = 0.5678 m | y ≥ 1.30 m plus wall support |

- Each task used seven uniform targets (0.6, 0.8, 1.0, 1.1, 1.2, 1.4, 1.6) and 24 fixed vectors sampled independently per actuator with Python `Random(20261227)`, rounded to five decimals. The generator restarted for each task.
- Additional nonuniform fixed inputs covered Walker's three actuators on a six-value grid (the uniform list without 1.1), every low/high assignment for PlatformJumper and every low/high row or column assignment for Climber. The endpoints were 0.6 and 1.6.
- Ten probes applied one action then held 1.0. They used the two uniform extremes, both alternating extreme patterns and the first six random vectors. Three more switched to 1.0 after 1, 5 or 10 calibration actions.
- All Walker and Climber probes reached their step limit. PlatformJumper reached the limit 141 times. Replaying the other 29 confirmed 21 overturns and eight native simulator instability stops. All earned zero.

The [native regression test](../../tests/native_evogym.py) keeps eight representative controls per task and checks each step against a second native environment. The broader sweep samples a continuous action space and cannot exclude every possible fixed vector.

Six additional isolated Compose trials exercised the Python client, simulation, monitor, recording and separate network-disabled verifier. Neutral targets of 1.0 scored 0 at steps 500, 1000 and 1000 for Walker, PlatformJumper and Climber respectively. Active inputs scored 100 at steps 307, 719 and 143. The recorded actions matched the submitted prefixes. Accumulated rewards matched the final and verifier records. Every video decoded to the action count plus one initial frame. No resource violations were recorded.

## Evidence checks

On the isolated coding run, the accepted sequence matched the step events. Adding the reward increments in order reproduced the final return and the independent grade. Rejected commands were logged separately and produced no video frame. The monitor found no violations. No paid model or interactive agent was run.

The shared report aggregator was checked with the calibration rows. Removing a task or marking a trial as an environment fault suppressed the full macro. An empty report had no observed score. Duplicate attempts were rejected and different observation profiles formed separate groups. The four positive calibration rows produced a macro of 100. This checks the scoring path and does not measure agent performance.

## Scope

- Merged `NJUAgent/main` at `a95d802`. The registry uses the shared client contract. Each task selects `coding`. Agent rationale and aggregation are in the [benchmark README](README.md).
- `python ci_checks/check-games.py` passed for 48 tasks. All 127 common and scoring tests and all 57 tests in `test_game_harbor.py` passed under the respective test environment and Harbor 0.31.0.
- The minimal run used a restricted staging copy, a Docker internal bridge with no default route, the task health check and the Python client in main. Compose supplied the main image, log volume and process. Monitor and main depended on simulator readiness. The monitor sealed before simulator collection. A separate verifier ran with `--network none`. The step-event count matched the final record, the initial frame plus one frame per submission decoded successfully, and `recording.json` reported no error. Resource enforcement was on. The verifier reported a valid live grade, monitor present and no violations.
- Harbor 0.31.0 was retried with restricted networking and an offline calibration controller. The native Harbor restricted launcher was blocked before trial execution on Docker Desktop with WSL2 kernel `6.6.87.2`. Harbor's kernel probe requires `CONFIG_NFT_FIB_INET`, absent here. No unrestricted fallback was used. The Compose run cannot establish that Harbor job results and artifacts agree. Model and privilege-trajectory review were outside this round.
