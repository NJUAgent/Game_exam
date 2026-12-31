# Integration check

## Stage 2 for suite 0.3.1

The base was main `a95d802ad086` and PR #89 at `545eb5c7c4d7` before these changes. The base was an ancestor of the PR. Results below use the updated frozen tasks and the episode-files 1.0.0 verifier binding.

Harbor 0.31.0 on WSL2 ran the coding route with Oracle, restricted networking and enforced resource monitoring. 4 of 4 tasks produced valid results. A separate offline Harbor regrade reproduced the reward and metric files byte for byte. Each valid trial rejected six independent changes to the collected evidence (score, action, swapped trace and each of the three required files removed in turn). Video decoding at 6 fps included the initial image plus one frame per step. The final frame was compared to the recorder PNG.

| Task | Seed | Steps | Frames | Native return | Primary | Goal |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| pyleste-custom-spire-i01-standard | 3 | 79 | 80 | 1 | 100 | yes |
| pyleste-custom-tower-i01-standard | 2 | 147 | 148 | 1 | 100 | yes |
| pyleste-room-100m-i01-standard | 0 | 67 | 68 | 1 | 100 | yes |
| pyleste-room-2100m-i01-standard | 1 | 34 | 35 | 1 | 100 | yes |

All four exit routes matched frame-by-frame room and button-mask checks. Controls covered death, early exit and the frame limit, including an exit on the last allowed frame. Custom rooms remain exam-specific.

The project check, common tests, Harbor integration tests and frozen-list ranking fixtures passed. The timing and fault fixtures exercise the shared service with a controlled clock. The Docker runs used normal deadlines. This review did not test a live model agent. The trusted simulator seal detects changes after collection under the host trust assumption.

```sh
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
PYTHONPATH=scripts:. python game_first_exam/tests/test_game_harbor.py
python game_first_exam/tests/check_suite_results.py pyleste
```

## Earlier evidence

The remaining sections concern earlier suite versions. They do not certify the current verifier.

## Suite 0.3.0 on native Harbor 0.31.0 in WSL2

Oracle used the public coding interface on revision `b5f1938`. Each trial ran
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
RGB error across the four comparisons ranged from 3.214 to 4.631 on a 0-255 scale.
The frozen-suite checks passed for all 48 tasks on this branch. All 57 Harbor
integration tests passed. The four scores describe reference runs only.

| Exam | Steps | Frames | Return | Primary | Stop reason | Monitor samples |
|---|---:|---:|---:|---:|---|---:|
| `pyleste-custom-spire-i01-standard` | 79 | 80 | 1.0 | 100 | policy_stop | 2 |
| `pyleste-custom-tower-i01-standard` | 147 | 148 | 1.0 | 100 | policy_stop | 2 |
| `pyleste-room-100m-i01-standard` | 67 | 68 | 1.0 | 100 | policy_stop | 2 |
| `pyleste-room-2100m-i01-standard` | 34 | 35 | 1.0 | 100 | policy_stop | 2 |

## 0.3.0 local verification without Docker

The new profile, action set, stopping rules, scores and frame counts were
tested locally with Python 3.12 and the pinned common dependencies. No model
was called. The Harbor run above followed these local checks.

| Check | Result |
|---|---:|
| `python ci_checks/check-games.py` on a clean WSL2 snapshot | 48/48 tasks |
| `bash game_first_exam/tests/run.sh common` in WSL2 | 118/118 tests |
| `python game_first_exam/tests/native_pyleste.py -v` on Windows | 5/5 tests |

The three local source blobs matched the [pinned GitHub tree](https://github.com/CelesteClassic/Pyleste/tree/db213e980908fb69c9ba7ddd3d4f215a450bc50f).
`PICO8.py` was `08a66996672c63f53336c2d289b759dc172dd6d4`,
`Carts/Celeste.py` was `54a2ef1f6b627570a53f9658267eb7deef9dadef`
and `CelesteUtils.py` was `92ddf82a345068890c2d11c78d33601292866de3`.
The cart SHA-256 matched [SOURCE.json](../../benchmarks/pyleste/SOURCE.json).

Run [the offline tests](../../tests/native_pyleste.py) from the root with
the pinned checkout in `PYLESTE_DIR`, its commit text file in
`PYLESTE_COMMIT_FILE`, and the verified sprite sheet path in `PYLESTE_CART`.

```bash
python game_first_exam/tests/native_pyleste.py -v
```

All 64 button masks and 15 aliases matched direct calls to the native
`set_inputs` API. The tests recorded the independent cart first because
Pyleste stores its active game in shared module variables. They compared
initial fingerprints, tiles, button bits, complete native object fields,
room changes and restart timing on every replayed frame, then checked the
exam reward and stop flags. A second test used the public Game session,
sealed final records, grader and MP4 decoder.

| Exam or probe | Accepted frames | MP4 frames | End | Outcome | Points |
|---|---:|---:|---|---|---:|
| Native 100 m | 67 | 68 | policy_stop | exited | 100 |
| Native 2100 m | 34 | 35 | policy_stop | exited | 100 |
| Custom tower | 147 | 148 | policy_stop | exited | 100 |
| Custom spire | 79 | 80 | policy_stop | exited | 100 |
| Last frame exit | 300 | 301 | policy_stop | exited | 100 |
| Exhaustion | 300 | 301 | step_limit | none | 0 |
| Spike death | 12 | 13 | policy_stop | dead | 0 |
| Early finish | 1 | 2 | agent_finished | none | 0 |

The grader rejected inconsistent room, timing and frame evidence. A
same-room spawn produced no reward. The original 15 aliases have identical
input and frame dynamics, but the richer state and larger action set change
player capabilities. Keep results for the two versions separate.

## Harbor reproduction

Use a clean checkout of the selected suite. Use a new job name for each run.

```bash
python ci_checks/check-games.py
RCB_LIMITS_ENFORCE=1 harbor run --game-suite pyleste --standard --game-network restricted -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name pyleste-local -y
```

The explicit network flag takes precedence over shell and project defaults. The restricted launcher prepares the task before starting Harbor. To grade the same sealed evidence in a separate job, keep the prepared task directories, Docker images and source job until verification finishes. The following command does not start another player.

```bash
export RCB_LIMITS_ENFORCE=1
python - <<'PY'
import json
from pathlib import Path

job = Path("jobs/pyleste-local").resolve()
config = json.loads((job / "config.json").read_text())
regrade = {
    "schema_version": 2,
    "source_jobs": [{"type": "local", "action": "regrade", "path": str(job)}],
    "tasks": config["tasks"],
    "environment": config["environment"],
    "retry": {"max_retries": 0},
}
(job.parent / "pyleste-regrade.json").write_text(json.dumps(regrade))
PY
harbor run -c jobs/pyleste-regrade.json --plugin game_network:AgentNetwork --jobs-dir jobs --job-name pyleste-regrade -y
```

## Historical 0.2.0 restricted Oracle verification on WSL2

The following evidence predates the expanded controls, state and policy
stops. It cannot validate the new task digests.

Branch suite 0.2.0. The selected 4 exams used native Harbor 0.31.0 with Docker Desktop and a separate network-disabled verifier. Resource enforcement was enabled. The Oracle used the public coding interface with no model host. Only the internal `sim` service was allowed during execution. Setup and grading had no egress.

Static checks passed for all 48 tasks in this branch. Common tests and the Harbor integration tests passed. Independent regrading used a second Harbor job with `source_jobs` set to `regrade` and the frozen task and environment configuration. We matched source trial IDs and compared reward and metrics files byte for byte. Each row below has a valid grade, a sealed monitor record without reported violations and a video with one initial frame plus one per accepted step. Scores are single reference runs. They do not estimate model performance.

| Exam | Seed | Steps | MP4 frames | Exam return | Primary | End | Monitor samples |
|---|---:|---:|---:|---:|---:|---|---:|
| `pyleste-custom-spire-i01-standard` | 3 | 79 | 80 | 1 | 100 | native_terminated | 3 |
| `pyleste-custom-tower-i01-standard` | 2 | 147 | 148 | 1 | 100 | native_terminated | 4 |
| `pyleste-room-100m-i01-standard` | 0 | 67 | 68 | 1 | 100 | native_terminated | 4 |
| `pyleste-room-2100m-i01-standard` | 1 | 34 | 35 | 1 | 100 | native_terminated | 5 |

All four trials used the native cartridge update loop. The MP4 is the adapter audit rendering. The program controls individual frame inputs through the public client.

Both Harbor jobs reported four completed trials. An external queue script returned a shell parsing error after both jobs had finished. It had been edited while running. Neither Harbor job recorded a trial error.
