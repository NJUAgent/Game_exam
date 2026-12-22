# Evolution Gym · EvoGym-CatcherMedium

You control a soft robot in the native Evolution Gym simulator. The native Catcher-v0 simulation uses the frozen 6x16 robot body (16 actuators) and a frozen initial package offset; the numeric observation plus package/progress fields are exposed.

**Task.** Catch the falling package in the native EvoGym Catcher task and keep its centre of mass at or above 0.50 m for at least 50 consecutive steps after it has descended.

## Rules
- **Drive the robot with a program.** Use the Python client to read the numeric observation vector and progress fields, then submit actuator targets. Your program may run many steps in one execution.
- **No reset or undo.** You get one episode. Stop submitting actions when `done` is true.
- **One action = one native simulation step.** Each accepted action advances EvoGym one step. The budget is 400 steps (one episode, 600 s wall clock).
- **Action format.** Submit a string of exactly 16 space-separated floats, each finite and in [0.6, 1.6] (the native EvoGym actuator range). For example `"1.0 0.8 1.2"` for a 3-actuator body. Wrong count/range raises `ValueError` without stepping.
- The falling package must be caught by the fixed 6x16 robot. After the package has descended below y = 1.5 m, keep its COM y at or above the native min height 0.50 m for **50 consecutive steps**.
- The observation exposes `package_com`, `hold_streak`, `best_hold_streak`, `min_height` and `hold_steps` so your program can measure the hold progress; the frozen drop seed itself is not printed.
- The service records your live episode and grades it. Leave your main control script at `/app/output/gen.py` for the record.
- **Nothing is put into your context automatically.** Observations come back as a Python dictionary with the native numeric vector and task-progress fields; what you print, inspect and store is your code's decision.

## Scoring
You earn **100 points** if after the package descends below 1.5 m, it stays at or above the native min_height 0.50 m for the frozen 50-step hold streak. Any other outcome, including a native failure/truncation or an illegal action, earns **0 points**.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
spec = game.spec()                            # interface settings
print(spec["action_schema"])                  # action format: 16 space-separated actuator targets in [0.6, 1.6]
print(spec["reset_budget"])                   # 0: no resets

obs = game.observe()                          # current snapshot without spending a step
print(obs["step"], obs["done"])
if not obs["done"]:
    data = obs["observation"]                 # native vector + progress fields
    print(data["action_dim"], len(data["observation"]))
    print(data["robot_com"], data["max_com_x"], data["max_com_y"])
    # For the Catcher exam also inspect data["package_com"], data["hold_streak"].
    # obs = game.step("1.0 0.8 1.2", expected_step=obs["step"])
```

### Observations
`observation` holds `observation` (the native EvoGym numeric observation vector as a list of floats), `action_dim`, `steps_left`, `time`, `robot_com` ([x, y]), `max_com_x`, `max_com_y`. Catcher additionally exposes `package_com` ([x, y]), `hold_streak`, `best_hold_streak`, `min_height`, `hold_steps`; Walker/PlatformJumper expose `target_x`; Climber exposes `target_height`. The native observation vector is the only raw simulator state; no hidden seed/body JSON is exposed.

### Actions and feedback
Each `step()` applies one native EvoGym step and returns the next snapshot with the same fields as `observe()` (`observation`, `step`, `done`, `steps_remaining`, `time_left_s`). `step` counts accepted actions; the native episode limit is 400 steps. `done` becomes true when the objective succeeds, the native simulator fails/truncates, or the budget is exhausted. `steps_remaining` is `None` because the service adds no cap beyond the native limit.

An unknown action format, wrong actuator count, out-of-range value or stale step raises `ValueError` without executing anything; call `observe()` before choosing your next move if a response was lost. A single `observe()` costs nothing; every accepted action advances the simulator.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
