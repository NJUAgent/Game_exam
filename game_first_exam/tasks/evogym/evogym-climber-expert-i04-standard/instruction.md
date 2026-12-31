# Evolution Gym · EvoGym-ClimberExpert

**Task.** Climb the pipe and stay above the target while bracing against both walls for 30 consecutive steps.

Your robot starts at COM (0.35, 0.35). All positions are in metres. The top and bottom rows each have five horizontal actuators. Each of the three middle rows has five vertical actuators.

## Rules
- Write your controller in `/app/output/gen.py`. Use the Python client to read observations and submit actions. Your program chooses what to print.
- You have one episode, 1000 native steps. There is no reset or undo.
- Each accepted action advances one native step. Stop when `done` is true. Success, native termination or truncation, or exhaustion of the budget ends the episode.

## Scoring
An objective reached on the final permitted action counts, including at native time-limit truncation. Native failure on that same action takes precedence.

Earn **100 points** by meeting the following requirements without a native failure. Otherwise you earn **0 points**. A missed hold step resets the streak.

For 30 consecutive steps, meet all three conditions.
- Raise your centre of mass (COM) to y ≥ 1.30.
- Keep your lowest vertex at y ≥ 0.95.
- Reach both pipe walls at x = 0.10 and 0.60. The leftmost vertex must be at x ≤ 0.105 and the rightmost at x ≥ 0.595.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
print(spec["action_schema"], spec["reset_budget"])
obs = game.observe()  # Read without advancing physics.
if not obs["done"]:
    data = obs["observation"]
    print(data["robot_com"], data["robot_bottom"], data["hold_streak"])
    action = " ".join(["1.0"] * data["action_dim"])  # One neutral action.
    obs = game.step(action, expected_step=obs["step"])
    print(obs["step"], obs["done"], obs["observation"]["steps_left"])
```

### Observations
The snapshot includes `step`, `done`, `time_left_s`, `steps_remaining` (the number of exam actions remaining) and `observation`. Inside `observation` you receive the 82-number native vector `observation`, `action_dim`, `steps_left`, `time`, `robot_com` ([x, y]), `max_com_x` and `max_com_y`. The vertex extremes are `robot_left`, `robot_right` and `robot_bottom`. Compare `hold_streak` with `hold_steps`. `target_height` is the COM threshold and `min_height` is the minimum height of the lowest vertex.

### Actions and feedback
Send exactly 25 finite decimal values in [0.6, 1.6] in row order from top to bottom and left to right, skipping empty cells, separated by single spaces, at most 512 characters total. `step()` returns an updated snapshot. The native reward tracks vertical displacement plus 0.2 times horizontal displacement with native failure penalties. Only the objective above determines the grade.

Invalid actions or stale step numbers raise `ValueError` without advancing the simulation. If a response is lost, call `observe()` to check the current step before acting again.

## External material
You may install packages, read installed code, and use public tools and pretrained controllers. Note any external resources used. Do not look up or download a ready-made solution to this exact task, including reference solutions. Network access is open.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
