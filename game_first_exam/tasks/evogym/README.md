# Evolution Gym

Source: `https://github.com/EvolutionGym/evogym` at commit `f63c649c688adda1accad5f86731aad96606388a` (MIT; PyPI release `evogym==2.0.0`, installed inside the sim image).

## Exams in suite 0.5.3

Each trial has one episode and 600 seconds. Passing earns 100 points and any other valid result earns 0. Native return is reported separately. A native failure ends the attempt.

| Exam and demo | Environment | Body | Actuators | Objective | Step limit | Calibration step |
|---|---|---|---:|---|---:|---:|
| [Walker](demo-walker-easy.md) | `Walker-v0` | `body2x3` | 3 | Reach centre of mass (COM) x ≥ 0.40 m | 500 | 307 |
| [Catcher](demo-catcher-medium.md) | `Catcher-v0` | `tray6x6` | 12 | Move right before impact and support the package for 50 consecutive steps | 400 | 198 |
| [PlatformJumper](demo-platformjumper-hard.md) | `PlatformJumper-v0` | `jumper3x3` | 7 | Clear the first gap and land on the next platform for 20 consecutive steps | 1000 | 719 |
| [Climber](demo-climber-expert.md) | `Climber-v2` | `climber5x5` | 25 | Climb the pipe and brace against both walls for 30 consecutive steps | 1000 | 143 |

Suite 0.5.1 rejects invalid actuator counts and values before charging a step. Suite 0.4.0 replaced the passive Catcher platform. Its scores are incompatible with earlier Catcher scores. See [validation](VALIDATION.md).

## Geometry and scoring

All distances are in metres. One native cell is 0.10 m. Suite 0.2.0 changes the two harder exams. Scores for these two tasks are incompatible with 0.1.0.

- **Catcher** starts at COM x = 2.50. The rigid U-shaped tray sits on six vertical and six horizontal actuators. At the first package COM y < 1.00, robot COM x must be ≥ 2.70. A package bottom ≤ 0.12 at any step disqualifies the run. For 50 consecutive steps after or including the approach check, package COM y must be ≥ 0.50 and COM x between the inner tray corners. The corners start at (2.30, 0.40) and (2.70, 0.40). Their heights must agree within 0.02 and the package bottom must be within 0.01 of their mean. The verifier checks the full series of robot x, package COM, package bottom and two tracked corner positions.
- **PlatformJumper** starts at COM (0.25, 0.75). The old x target of 0.60 was on the starting platform. A crossing now requires a sample with COM x in [2.00, 2.10] and the lowest vertex above 0.81. Then for 20 steps the whole body must be within x ∈ [2.10, 3.10], COM x ≥ 2.35 and the lowest vertex within 0.01 of the 0.80 landing surface. COM y must stay ≥ 0.40 throughout the episode.
- **Climber** starts at COM (0.35, 0.35). The old body needed only 0.025 of upward displacement. For 30 steps COM y must be ≥ 1.30, the lowest vertex ≥ 0.95, the left edge ≤ 0.105 and the right edge ≥ 0.595. The horizontal limits approximate bracing against the walls at 0.10 and 0.60 using a 5 mm tolerance.
- All three holds use vertex positions as geometric evidence. They do not measure contact forces. A missed step resets the current streak. The isolated verifier recounts the streak from sealed geometry and COM samples. It checks crossing order for PlatformJumper, native failure, dimensions, step counts and thresholds. It does not replay the physics.

## Interface and calibration

The adapter preserves EvoGym 2.0.0 dynamics, native rewards, failure conditions and time limits. Suite 0.5.2 separates the exam stop from Gymnasium termination. Native failure (`native_terminated`) earns zero. A native time limit (`native_truncated`) still credits an objective met on that action. Otherwise meeting the objective ends play via `policy_stop`, before the `max_steps` budget check. Exhausting the exam budget alone yields `step_limit`. The bodies, trajectories and objective thresholds are unchanged. Bodies are fixed in `adapter.py`. In `jumper3x3` the top row has three horizontal actuators and the two legs have two vertical actuators each. In `climber5x5` the top and bottom rows act horizontally and the three middle rows act vertically.

The agent receives the numeric native observation, COM, progress and remaining steps. Submit one space-separated decimal per actuator in [0.6, 1.6]. The simulator records the live episode under Xvfb. Video is for inspection only.

The table gives one successful local calibration per task using the native service, Python client and separate verifier in network-disabled containers. These are feasibility checks, not model success rates. The instance files pin the engine, body, thresholds and initial state hash.

## Tasks

| Task | Family | Env id | Total native budget |
|---|---|---|---|
| `evogym-walker-easy-i01-standard` | `walker-easy` | `EvoGym-WalkerEasy` | 500 steps |
| `evogym-catcher-medium-i02-standard` | `catcher-medium` | `EvoGym-CatcherMedium` | 400 steps |
| `evogym-platformjumper-hard-i03-standard` | `platformjumper-hard` | `EvoGym-PlatformJumperHard` | 1000 steps |
| `evogym-climber-expert-i04-standard` | `climber-expert` | `EvoGym-ClimberExpert` | 1000 steps |

## Harbor 0.31.0 and agent selection

All tasks declare `coding` through `metadata.agent_instructions.by_type` and use `client_exam.py` with `GameClient`. The controller submits 3, 12, 7 or 25 decimal targets per step from numeric state. A program can control hundreds of native steps per episode. These tasks have action-stepped time and no image input, canvas or viewer. No direct model or desktop interface is registered.

Use the default `restricted` launch. The public source template is rewritten by `game_network.stage` before trial execution. Setup and the separate verifier are offline. The agent reaches `sim` and at most the approved model host. The simulator has only an internal bridge. Both main and the resource monitor depend on the simulator's HTTP health check. The check uses `/status` so warm-up spends no game time.

Rank by descending mean primary score per family, then average families equally within one complete suite and observation mode. Equal scores tie. The report exposes a partial observed macro when families are missing. Each planned task contributes one valid result. The report rejects duplicate attempts for the same task. A selected subset can be complete for its own report, so compare the selected task list with the frozen suite before publishing a full-suite score. Never count missing infrastructure results as losses. Keep native returns and binary success rates separate.

The shared `Game` service validates the public grammar before it counts a submission. An optional read-only `is_legal_action` check handles state-dependent constraints. A rejected action leaves the observation and step intact. A simulator exception invalidates the trial. The monitor starts after the simulator becomes healthy. The service timer starts on first observation or accepted action. The client caps its displayed time by the remaining session budget.

See [validation and limitations](VALIDATION.md).

## Reference runs

Suite 0.5.3 includes a fixed-seed control sequence for each task. Harbor uploads it to the Oracle only. The script uses the same public GameClient and decision budget as a coding submission. These trajectories check reproducibility and grading, not generalization.

## Sealed evidence in suite 0.5.3

Build `episode-files` with the other pinned dependencies. After the agent stops and the simulator closes its recorder, the simulator hashes `final.json` and `episode.jsonl`. The offline verifier requires both files and the simulator manifest, checks the ordered requests, rewards and terminal event, then applies the native metric rules. A missing or inconsistent record invalidates the trial. This relies on trusted simulator storage and Harbor collection. It does not authenticate a compromised host. Prior runs without this seal cannot certify the new verification path.

## Ranking checks

Run `python game_first_exam/tests/check_suite_results.py evogym` for the frozen-list fixtures. Pass a complete Harbor job directory as the second argument to check recorded scores. Rank higher primary scores first, with equal scores tied. Average tasks within each family, then weight families equally within a reporting group. A missing or invalid task prevents a complete ranking. These are single-controller exams. Fixed opponents are not leaderboard entrants.
