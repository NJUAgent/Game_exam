# Mario Kart 64 · MK64-Luigi-Target

You control Mario in You start at the frozen Luigi Raceway Time Trial start save in Mario Kart 64 (mupen64plus emulator). The race runs in real time on the native mupen64plus emulator; the screen is the only observation.

**Task.** Complete all three laps of Luigi Raceway in the native Time Trial mode inside the frozen target time. The target time is an instance field; the native race must finish and the measured race time must not exceed it.

## Rules
- **Drive the race with a program.** Use the Python client to read the screen observation and submit controller actions. Your program may run many frames in one execution.
- **No reset or undo.** You get one episode. Stop submitting actions when `done` is true.
- **One action = one native frame.** Each accepted action advances the emulator one frame. The native frame budget is 10800 frames (180 s of game time at 60 frames per second). The frozen target time is 150 s (a calibration placeholder); the budget is 180 s of game time. The episode ends early when the native race ends (success) or the budget is exhausted (failure).
- The service records your live episode and grades it. Leave your main control script at `/app/output/gen.py` for the record.
- **Nothing is put into your context automatically.** Observations come back as a PNG in a Python dictionary. What you print, inspect and store is your code's decision.

## Scoring
You earn **100 points** if the race finishes three laps and the measured race time is at most the frozen target time (150 s placeholder; calibrate on the real game) within the 180 s of game time (10800 native frames) budget. A budget timeout or any other outcome earns **0 points**.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
spec = game.spec()                            # interface settings
print(spec["action_schema"]["enum"])          # the 12 discrete controller action names
print(spec["reset_budget"])                   # 0: no resets

obs = game.observe()                          # current snapshot without spending a frame
print(obs["step"], obs["done"])               # accepted frames so far and whether the episode ended
if not obs["done"]:
    game.save_image(obs, "/app/output/frame.png")   # decode image_png_base64 to a PNG file
    print(obs["observation"]["image_width"], obs["observation"]["image_height"])

# Replace "straight" with an action chosen from the frame.
# if not obs["done"]:
#     obs = game.step("straight", expected_step=obs["step"])  # one native frame
#     print(obs["step"], obs["done"])
```

### Observations
`observation` is the live emulator screen encoded as a PNG: `image_png_base64`, `image_width` and `image_height`. Use `game.save_image(obs, path)` to write the PNG and view it. The client exposes no numbers beyond the frame; the HUD on the frame shows the lap counter and race timer.

### Actions and feedback
Each `step()` applies one controller action for one native frame and returns the next snapshot with the same fields as `observe()` (`observation`, `step`, `done`, `steps_remaining`, `time_left_s`). `step` counts accepted frames; the native budget ends the episode at 10800. `done` becomes true when the native race ends or the budget is exhausted. `steps_remaining` is `None` because the service adds no cap beyond the native limit.

The 12 actions: `noop`, `straight`, `brake`, `back_up`, `soft_left`, `left`, `hard_left`, `extreme_left`, `soft_right`, `right`, `hard_right`, `extreme_right` (the upstream Luigi Raceway discrete controller; each maps to a frozen joystick X/Y and A/B button state). Pass the current `step` as `expected_step`. An unknown action or stale step raises `ValueError` without executing anything; call `observe()` before choosing your next move if a response was lost. A single `observe()` costs nothing; every accepted action advances the emulator one frame.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
