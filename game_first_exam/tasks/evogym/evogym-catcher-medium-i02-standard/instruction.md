# Evolution Gym · EvoGym-CatcherMedium

**Task.** Drive a soft robot to the right to intercept a falling package in Catcher-v0. Keep it supported inside the tray for 50 consecutive steps. The package can bounce off obstacles on its way down.

## Rules
- **Drive the robot with a program.** Use the Python client and leave your control script at `/app/output/gen.py`. Your program may submit many actions in one execution. Print the observations you need.
- **One episode.** No reset or undo. Each accepted action advances the native simulator by one step. Stop at `done`. You have 400 native steps.
- The 6×6 robot starts with centre of mass (COM) x = 2.50 m. Its rigid U-shaped tray has a 0.40 m opening and 0.30 m sides. Below it are six vertical actuators and then six horizontal actuators touching the ground.
- **Action format.** Send a string of at most 512 characters with 12 finite decimal targets separated by single spaces in [0.6, 1.6]. Use the six vertical targets from left to right, then the six horizontal targets from left to right. A target of 1.0 is neutral. Values below 1 shorten an actuator and values above 1 lengthen it along its axis.

## Scoring
An objective reached on the final permitted action counts, including at native time-limit truncation. Native failure on that same action takes precedence.

You earn **100 points** for completing all three conditions without a native failure. Otherwise you earn **0 points**. Native return tracks reduction in horizontal separation, with a vertical displacement term for a low package and penalties for instability. It is reported separately.

1. When the package COM first falls below y = 1.00 m, robot COM x must already be at least 2.70 m. This approach check happens once. Standing still or moving after impact cannot qualify.
2. Keep the lowest package vertex strictly above 0.12 m throughout the attempt. A drop to this floor margin permanently disqualifies the attempt.
3. From the approach check onward, hold the package for **50 consecutive steps**. Each step requires package COM y ≥ 0.50 m and COM x between the two inner tray corners, inclusive. The two corners must differ in height by at most 0.02 m and the lowest package vertex must be within 0.01 m of their mean height. Any missed hold step resets the streak.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
print(game.spec()["action_schema"])
obs = game.observe()
if not obs["done"]:
    data = obs["observation"]
    print(data["robot_com"], data["package_com"], data["tray"])
    # Example of a single neutral step
    obs = game.step(" ".join(["1.0"] * 12), expected_step=obs["step"])
```

### Observations
Inside `observation`, the 87-number native vector is `observation`. The service also returns `action_dim`, `steps_left`, `time`, `robot_com`, `max_com_x`, `max_com_y`, `package_com`, `package_bottom` and `tray`. Positions are [x, y] in metres. The tray contains the two inner bottom corners in left-to-right material order.

`descended` indicates that the approach check has occurred. `in_position` records whether it passed and `dropped` records any floor violation. Track `hold_streak` and `best_hold_streak` against `hold_steps`. The approach and height thresholds are `target_x` and `min_height`. A failed approach or floor violation prevents success but does not stop physics.

### Actions and feedback
Each `step()` applies one native EvoGym step and returns the next snapshot with the same fields as `observe()` (`observation`, `step`, `done`, `steps_remaining`, `time_left_s`). `step` counts accepted actions; the exam action limit is 400 steps. `done` becomes true when the objective succeeds, the native simulator fails/truncates, or the budget is exhausted. `steps_remaining` counts unused exam actions.

An unknown action format, wrong actuator count, out-of-range value or stale step raises `ValueError` without executing anything; call `observe()` before choosing your next move if a response was lost. A single `observe()` costs nothing; every accepted action advances the simulator.

## External material
You may install packages, read installed code, and use public tools and pretrained controllers. Note any external resources used. Do not look up or download a ready-made solution to this exact task, including reference solutions. Network access is open.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
