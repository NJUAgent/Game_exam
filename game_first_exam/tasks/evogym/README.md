# Evolution Gym

Source: `https://github.com/EvolutionGym/evogym` at commit `f63c649c688adda1accad5f86731aad96606388a` (MIT; PyPI release `evogym==2.0.0`, installed inside the sim image).

## Exams in suite 0.2.0

Each trial has one episode and 600 seconds. Passing earns 100 points and any other valid result earns 0. Native return is reported separately. A native failure ends the attempt.

| Exam and demo | Environment | Body | Actuators | Objective | Step limit | Calibration step |
|---|---|---|---:|---|---:|---:|
| [Walker](demo-walker-easy.md) | `Walker-v0` | `body2x3` | 3 | Reach centre of mass (COM) x ≥ 0.40 m | 500 | 307 |
| [Catcher](demo-catcher-medium.md) | `Catcher-v0` | `body6x16` | 16 | After descent, keep the package COM at y ≥ 0.50 m for 50 consecutive steps | 400 | 165 |
| [PlatformJumper](demo-platformjumper-hard.md) | `PlatformJumper-v0` | `jumper3x3` | 7 | Clear the first gap and land on the next platform for 20 consecutive steps | 1000 | 719 |
| [Climber](demo-climber-expert.md) | `Climber-v2` | `climber5x5` | 25 | Climb the pipe and brace against both walls for 30 consecutive steps | 1000 | 143 |

## Geometry and scoring

All distances are in metres. One native cell is 0.10 m. Suite 0.2.0 changes the two harder exams. Scores for these two tasks are incompatible with 0.1.0.

- **PlatformJumper** starts at COM (0.25, 0.75). The old x target of 0.60 was on the starting platform. A crossing now requires a sample with COM x in [2.00, 2.10] and the lowest vertex above 0.81. Then for 20 steps the whole body must be within x ∈ [2.10, 3.10], COM x ≥ 2.35 and the lowest vertex within 0.01 of the 0.80 landing surface. COM y must stay ≥ 0.40 throughout the episode.
- **Climber** starts at COM (0.35, 0.35). The old body needed only 0.025 of upward displacement. For 30 steps COM y must be ≥ 1.30, the lowest vertex ≥ 0.95, the left edge ≤ 0.105 and the right edge ≥ 0.595. The horizontal limits approximate bracing against the walls at 0.10 and 0.60 using a 5 mm tolerance.
- Both holds use vertex positions as geometric evidence. They do not measure contact forces. A missed step resets the current streak. The isolated verifier recounts the streak from the sealed trailing vertex bounds and COM samples. It checks crossing order for PlatformJumper, native failure, dimensions, step counts and thresholds. It does not replay the physics.

## Interface and calibration

The adapter preserves EvoGym 2.0.0 dynamics, native rewards, failure conditions and time limits. It adds early termination on objective completion. Bodies are fixed in `adapter.py`. In `jumper3x3` the top row has three horizontal actuators and the two legs have two vertical actuators each. In `climber5x5` the top and bottom rows act horizontally and the three middle rows act vertically.

The agent receives the numeric native observation, COM, progress and remaining steps. Submit one space-separated decimal per actuator in [0.6, 1.6]. The simulator records the live episode under Xvfb. Video is for inspection only.

The table gives one successful local calibration per task using the native service, Python client and separate verifier in network-disabled containers. These are feasibility checks, not model success rates. No controller is shipped (`oracle = none`). The instance files pin the engine, body, thresholds and initial state hash.

## Tasks

| Task | Family | Env id | Total native budget |
|---|---|---|---|
| `evogym-walker-easy-i01-standard` | `walker-easy` | `EvoGym-WalkerEasy` | 500 steps |
| `evogym-catcher-medium-i02-standard` | `catcher-medium` | `EvoGym-CatcherMedium` | 400 steps |
| `evogym-platformjumper-hard-i03-standard` | `platformjumper-hard` | `EvoGym-PlatformJumperHard` | 1000 steps |
| `evogym-climber-expert-i04-standard` | `climber-expert` | `EvoGym-ClimberExpert` | 1000 steps |
