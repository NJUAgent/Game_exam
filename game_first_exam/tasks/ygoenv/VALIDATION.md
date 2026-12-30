# Integration check

## Stage 2 for suite 0.2.1

The base was main `a95d802ad086` and PR #109 at `37cef1d2ae6e` before these changes. The base was an ancestor of the PR. Results below use the updated frozen tasks and the episode-files 1.0.0 verifier binding.

Harbor 0.31.0 on WSL2 ran the coding route with Oracle, restricted networking and enforced resource monitoring. 4 of 4 tasks produced valid results. A separate offline Harbor regrade reproduced the reward and metric files byte for byte. Each valid trial rejected six independent changes to the collected evidence (score, action, swapped trace and each of the three required files removed in turn). Video decoding at 6 fps included the initial image plus one frame per step. The final frame was compared to the recorder PNG.

| Task | Seed | Steps | Frames | Native return | Primary | Goal |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| ygoenv-blue-eyes-i01-standard | 0 | 81 | 82 | -0.60000002 | 0 | no |
| ygoenv-mirror-match-i02-standard | 1 | 131 | 132 | 0.5625 | 100 | yes |
| ygoenv-rl-best-of-5-i03-standard | 2 | 340 | 341 | -1.5090418 | 0 | no |
| ygoenv-rl-three-decks-i04-standard | 3 | 244 | 245 | -0.50757575 | 0 | no |

The reference passed Mirror Match. A first-legal control won 0/1, 1/1, 2/5 and 0/3 duels in task order, against 0/1, 1/1, 2/5 and 1/3 for the reference. Native checks covered both seats. Threshold fixtures alone cannot establish that all goals are reachable.

Additional offline quality checks used only the public legal rows. A policy prioritizing attacks, summons and effects with tie-breaking RNG seed 0 won Blue-Eyes in 50 steps and Best of 5 by 5/5 in 258 steps. Three Decks required calibration. Eight initial controls and nine additional controls fell short. Combining public action priorities by visible duel number in a fresh series yielded 3/3 in 226 steps. An alternative fixed schedule also won 3/3. No deck identities, hidden engine state or reference action sequence were supplied to either controller. These are selected reachability examples on the frozen instances. They do not replace the Oracle results above or estimate generalization.

The project check, common tests, Harbor integration tests and frozen-list ranking fixtures passed. The timing and fault fixtures exercise the shared service with a controlled clock. The Docker runs used normal deadlines. This review did not test a live model agent. The trusted simulator seal detects changes after collection under the host trust assumption.

```sh
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
PYTHONPATH=scripts:. python game_first_exam/tests/test_game_harbor.py
python game_first_exam/tests/check_suite_results.py ygoenv
```

## Earlier evidence

The remaining sections concern earlier suite versions. They do not certify the current verifier.

## Restricted Oracle verification on WSL2

Branch suite 0.2.0. The selected 4 exams used native Harbor 0.31.0 with Docker Desktop and a separate network-disabled verifier. Resource enforcement was enabled. The Oracle used the public coding interface with no model host. Only the internal `sim` service was allowed during execution. Setup and grading had no egress.

Run from a clean checkout after preparing the dependencies described in the README. Use a new job name for each run.

```bash
python ci_checks/check-games.py
RCB_LIMITS_ENFORCE=1 harbor run --game-suite ygoenv --standard --game-network restricted -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name ygoenv-local -y
```

The explicit network flag takes precedence over shell and project defaults. The restricted launcher prepares the task before starting Harbor. To grade the same sealed evidence in a separate job, keep the prepared task directories, Docker images and source job until verification finishes. The following command does not start another player.

```bash
export RCB_LIMITS_ENFORCE=1
python - <<'PY'
import json
from pathlib import Path

job = Path("jobs/ygoenv-local").resolve()
config = json.loads((job / "config.json").read_text())
regrade = {
    "schema_version": 2,
    "source_jobs": [{"type": "local", "action": "regrade", "path": str(job)}],
    "tasks": config["tasks"],
    "environment": config["environment"],
    "retry": {"max_retries": 0},
}
(job.parent / "ygoenv-regrade.json").write_text(json.dumps(regrade))
PY
harbor run -c jobs/ygoenv-regrade.json --plugin game_network:AgentNetwork --jobs-dir jobs --job-name ygoenv-regrade -y
```

Static checks passed for all 48 tasks in this branch. Common tests and the Harbor integration tests passed. Independent regrading used a second Harbor job with `source_jobs` set to `regrade` and the frozen task and environment configuration. We matched source trial IDs and compared reward and metrics files byte for byte. Each row below has a valid grade, a sealed monitor record without reported violations and a video with one initial frame plus one per accepted step. Scores are single reference runs. They do not estimate model performance.

| Exam | Seed | Steps | MP4 frames | Native return | Primary | End | Monitor samples |
|---|---:|---:|---:|---:|---:|---|---:|
| `ygoenv-blue-eyes-i01-standard` | 0 | 81 | 82 | -0.6 | 0 | native_terminated | 3 |
| `ygoenv-mirror-match-i02-standard` | 1 | 131 | 132 | 0.5625 | 100 | native_terminated | 4 |
| `ygoenv-rl-best-of-5-i03-standard` | 2 | 340 | 341 | -1.50904 | 0 | native_terminated | 7 |
| `ygoenv-rl-three-decks-i04-standard` | 3 | 244 | 245 | -0.507576 | 0 | native_terminated | 6 |

The baseline selects legal public action rows. The win condition depends on the seat and series, not the sign of the raw cumulative reward.
