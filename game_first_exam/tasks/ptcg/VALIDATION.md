# PTCG integration check

## Stage 2 for suite 0.2.1

The base was main `a95d802ad086` and PR #19 at `1ac854f07ee1` before these changes. The base was an ancestor of the PR. Results below use the updated frozen tasks and the episode-files 1.0.0 verifier binding.

Harbor 0.31.0 on WSL2 ran the coding route with Oracle, restricted networking and enforced resource monitoring. 7 of 8 tasks produced valid results. A separate offline Harbor regrade reproduced the reward and metric files byte for byte. Each valid trial rejected six independent changes to the collected evidence (score, action, swapped trace and each of the three required files removed in turn). Video decoding at 6 fps included the initial image plus one frame per step. The final frame was compared to the recorder PNG.

| Task | Seed | Steps | Frames | Native return | Primary | Goal |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| ptcg-vs-first-i01-standard | 2 | 85 | 86 | 0.995 | 0 | no |
| ptcg-vs-greedy-i01-standard | 1 | 76 | 77 | 0.43 | 1 | yes |
| ptcg-vs-random-i01-standard | 0 | 100 | 101 | 1.31 | 1 | yes |
| ptcg-vs-llm-expel-i01-standard | 9 | - | - | - | - | pending |
| ptcg-vs-llm-i01-standard | 3 | 74 | 75 | 0.77 | 0 | no |
| ptcg-vs-llm-react-i01-standard | 7 | 144 | 145 | 0.36 | 0 | no |
| ptcg-vs-llm-reasoning-i01-standard | 4 | 136 | 137 | 1.645 | 0 | no |
| ptcg-vs-llm-reflexion-i01-standard | 8 | 29 | 30 | 0.83 | 0 | no |

Three local opponents and four remote opponents finished. The host service received HTTP 402 during ExpeL setup. The run is incomplete. Do not rank the full suite or count this failure as a loss. Local native comparisons covered First, Greedy and Random. Remote inferences need not replay deterministically.

The project check, common tests, Harbor integration tests and frozen-list ranking fixtures passed. The timing and fault fixtures exercise the shared service with a controlled clock. The Docker runs used normal deadlines. This review did not test a live model agent. The trusted simulator seal detects changes after collection under the host trust assumption.

```sh
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
PYTHONPATH=scripts:. python game_first_exam/tests/test_game_harbor.py
python game_first_exam/tests/check_suite_results.py ptcg
```

## Earlier evidence

The remaining sections concern earlier suite versions. They do not certify the current verifier.

## Restricted Oracle verification on WSL2

Branch suite 0.2.0. The selected 3 exams used native Harbor 0.31.0 with Docker Desktop and a separate network-disabled verifier. Resource enforcement was enabled. The Oracle used the public coding interface with no model host. Only the internal `sim` service was allowed during execution. Setup and grading had no egress.

Run from a clean checkout after preparing the dependencies described in the README. Use a new job name for each run.

```bash
python ci_checks/check-games.py
RCB_LIMITS_ENFORCE=1 harbor run --game-suite ptcg --standard --game-network restricted -x '*vs-llm*' -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name ptcg-local -y
```

The explicit network flag takes precedence over shell and project defaults. The restricted launcher prepares the task before starting Harbor. To grade the same sealed evidence in a separate job, keep the prepared task directories, Docker images and source job until verification finishes. The following command does not start another player.

```bash
export RCB_LIMITS_ENFORCE=1
python - <<'PY'
import json
from pathlib import Path

job = Path("jobs/ptcg-local").resolve()
config = json.loads((job / "config.json").read_text())
regrade = {
    "schema_version": 2,
    "source_jobs": [{"type": "local", "action": "regrade", "path": str(job)}],
    "tasks": config["tasks"],
    "environment": config["environment"],
    "retry": {"max_retries": 0},
}
(job.parent / "ptcg-regrade.json").write_text(json.dumps(regrade))
PY
harbor run -c jobs/ptcg-regrade.json --plugin game_network:AgentNetwork --jobs-dir jobs --job-name ptcg-regrade -y
```

Static checks passed for all 52 tasks in this branch. Common tests and the Harbor integration tests passed. Independent regrading used a second Harbor job with `source_jobs` set to `regrade` and the frozen task and environment configuration. We matched source trial IDs and compared reward and metrics files byte for byte. Each row below has a valid grade, a sealed monitor record without reported violations and a video with one initial frame plus one per accepted step. Scores are single reference runs. They do not estimate model performance.

| Exam | Seed | Steps | MP4 frames | Native return | Primary | End | Monitor samples |
|---|---:|---:|---:|---:|---:|---|---:|
| `ptcg-vs-first-i01-standard` | 2 | 85 | 86 | 0.995 | 0 | native_terminated | 9 |
| `ptcg-vs-greedy-i01-standard` | 1 | 76 | 77 | 0.43 | 1 | native_terminated | 8 |
| `ptcg-vs-random-i01-standard` | 0 | 100 | 101 | 1.31 | 1 | native_terminated | 8 |

An additional offline comparison in `game_first_exam/tests/native_ptcg.py` used two seeded copies of the pinned ptcg-engine. Reset observations, subsequent observations, legal choices, rewards and ending flags agreed for all 143, 191 and 206 engine actions including automatic replies against First, Greedy and Random respectively. Public steps only count Player 1 decisions.

## Native Harbor 0.31.0 on WSL2

This is the PTCG subset of one seven-task Oracle job across the PTCG and VGC branches. The test used Docker Desktop on kernel `6.6.87.2-microsoft-standard-WSL2` with resource enforcement enabled. API counts include warm-ups. One sample per exam verifies execution and scoring only.

| Exam | Seed | API calls | Steps | MP4 frames | Native return | Win | Monitor samples |
|---|---:|---:|---:|---:|---:|---:|---:|
| ptcg-vs-llm-expel-i01-standard | 9 | 870 | 87 | 88 | 1.4 | 1 | 42 |
| ptcg-vs-llm-i01-standard | 3 | 38 | 118 | 119 | 0.75 | 0 | 7 |
| ptcg-vs-llm-react-i01-standard | 7 | 40 | 93 | 94 | 1.06 | 1 | 14 |
| ptcg-vs-llm-reasoning-i01-standard | 4 | 12 | 14 | 15 | 0.17 | 0 | 4 |
| ptcg-vs-llm-reflexion-i01-standard | 8 | 558 | 23 | 24 | 0.995 | 0 | 8 |

Reflexion completed five unscored games (137, 180, 109, 52 and 52 actions). ExpeL also completed five (160, 143, 160, 162 and 125). Main and the monitor started after readiness. The ReAct win and the losses all passed the same verifier.

All seven trials ended at native termination without a Harbor exception, rejected action, resource violation or retry of a trial. Every distinct accepted step had one request ID. Reward sums agreed with final returns. The video decoded to one initial frame and one frame per step. Harbor recorded separate verifiers, valid live grades and a complete GameRecords report.

A second Harbor job used `source_jobs` with action `regrade`, the same staged tasks and no opponent credential. It restored evidence without executing an agent. All seven pairs of `reward.json` and `metrics.json` files matched byte for byte. See [regrade instructions](../../../docs/VALIDATION.md).

The agent policy went from no network to only `sim` and back to no network. The verifier remained on no network throughout. The two internal agent bridges and one verifier bridge were distinct in each trial, with 21 unique bridge IDs. No agent model route was granted. The host alone handled DeepSeek opponent calls.

The first diagnostic batch was discarded after an interrupted ReAct reply and a failing post-revocation test. The reported run used stable request IDs and kernel-level denial on revocation. The closed-bridge regression tested an authorized service and an unapproved peer across both transitions. The two branches independently passed `check-games.py`, 57 Harbor tests, nine offline tests, six opponent tests and five WSL tests including the Docker check.

To run the combined selection in a checkout containing both suites, set `GAME_OPPONENT_DEEPSEEK_KEY` on the trusted host and run the following command. This incurs API charges. For one branch use the corresponding suite and family commands below.

```bash
RCB_LIMITS_ENFORCE=1 harbor run --game-suite all --standard -i 'ptcg-vs-llm*' -i 'vgc-vs-llm*' -n 5 \
  -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```

## Earlier Compose validation

The reference programs played against real DeepSeek Flash opponents. These single trials check the protocol and grading. They cannot estimate win rates. Calls include all inference during warm-up.

| Task | Seed | API replies | Public steps | MP4 frames | Native return | Win |
|---|---:|---:|---:|---:|---:|---:|
| ptcg-vs-llm-i01-standard | 3 | 50 | 118 | 119 | 0.73 | 0 |
| ptcg-vs-llm-reasoning-i01-standard | 4 | 11 | 17 | 18 | 0.18 | 0 |
| ptcg-vs-llm-react-i01-standard | 7 | 93 | 97 | 98 | 1.105 | 0 |
| ptcg-vs-llm-reflexion-i01-standard | 8 | 400 | 23 | 24 | 0.83 | 0 |
| ptcg-vs-llm-expel-i01-standard | 9 | 715 | 99 | 100 | 2.57 | 0 |

The run used Harbor 0.31.0 task staging in restricted mode, then Docker Compose with enforcement enabled. The reference program ran in main. All three application containers lacked a default route and failed the external TCP probe. Main could not resolve the opponent. Neither API credentials nor a Docker socket were provided to the containers. Only the host decision process contacted the provider. The monitor sealed before simulator collection.

Each run ended by native termination. The count of accepted actions and the sum of their rewards agreed with the final record. The decoded video contained the initial frame plus one per action. A separate verifier ran with `--network none`, read-only evidence, one CPU and 1 GiB RAM. Each grade had `result_valid=true`, `graded_by_live=1`, zero infrastructure errors, a present monitor and no resource violations. A fresh offline verifier reproduced the reward record. Flipping only the win flag on an evidence copy invalidated that grade.

The native Harbor launch stopped before execution with `network_mode='allowlist' is not supported`. Docker Desktop on WSL2 kernel 6.6.87.2 lacks Harbor's required NFT_FIB_INET support. That historical run used Compose only. The Harbor run above supersedes this limitation on the tested WSL2 kernel.

Self-checks on the branch covered 52 frozen tasks with `python ci_checks/check-games.py`, 121 common and scoring tests, 57 Harbor integration tests and 5 opponent tests. To reproduce the checks from the repository root with the project installed, run the following commands. The final launch commands require the dedicated host credential and incur API charges.

```bash
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
python game_first_exam/tests/test_game_harbor.py
python game_first_exam/tests/test_game_opponent.py
export RCB_LIMITS_ENFORCE=1
harbor run --game-suite ptcg --standard --family vs-llm -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```

Reflexion and ExpeL both logged five completed unscored games before readiness. The last schema edit only permits null inference fields in the three local tasks. All five remote records were independently regraded with the final verifier images.
