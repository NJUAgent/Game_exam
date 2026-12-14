# DSLE · DSLE-AsylumDemon (boosted)

You control a boosted character waiting at the fog gate of the Asylum Demon in Dark Souls: Remastered. The fight runs in real time on the native game engine. You start on the boosted scenario save with full health and estus; the boss starts at full health. The only observation is the live game frame, which shows both health bars.

**Task.** Use the Python client to read the game frame and submit one of 14 combat actions per step. Deal at least 25% of the boss's maximum health as damage before the fight's native budget runs out, and stay alive: your character must survive until the episode ends.

## Rules
- **Drive the fight with a program.** Use the Python client to read observations and execute actions. Your program may run many actions in a loop.
- **No reset or undo.** You get one episode. Stop submitting actions when `done` is true.
- **Real-time game and native budget.** Each accepted action is held for 250 ms of game time and then released. The native budget is 480 accepted actions (120 s of game time). The boss keeps fighting in real time between your calls, so a slow program bleeds health without acting.
- The service records your live episode and grades it. Leave your main control script at `/app/output/gen.py` for the record.
- **Nothing is put into your context automatically.** Observations come back as a PNG in a Python dictionary. What you print, inspect and store is your code's decision.

## Scoring
You earn **100 points** if, when the episode ends, the boss has taken at least 25% of its maximum health as damage **and your character is still alive**. Dying before the episode ends scores **0 points**, even if you dealt 25% or more damage before dying. Any other outcome also earns **0 points**.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
spec = game.spec()                            # interface settings
print(spec["action_schema"]["enum"])          # the 14 action names
print(spec["reset_budget"])                   # 0: no resets

obs = game.observe()                          # current snapshot without spending an action
print(obs["step"], obs["done"])               # accepted actions so far and whether the episode ended
if not obs["done"]:
    game.save_image(obs, "/app/output/frame.png")   # decode image_png_base64 to a PNG file
    print(obs["observation"]["image_width"], obs["observation"]["image_height"])  # 800 600

# Replace "roll_forward" with an action chosen from the frame.
# if not obs["done"]:
#     obs = game.step("roll_forward", expected_step=obs["step"])  # one held-and-released action
#     print(obs["step"], obs["done"])
```

### Observations
`observation` is the live game frame encoded as a PNG: `image_png_base64` (800×600 grayscale) plus `image_width` and `image_height`. Use `game.save_image(obs, path)` to write the PNG and view it. The frame shows the fight from the player's view, including the boss and both health bars. The client exposes no numbers beyond the frame.

### Actions and feedback
Each `step()` holds the chosen action for 250 ms of game time and returns the next snapshot with the same fields as `observe()` (`observation`, `step`, `done`, `steps_remaining`, `time_left_s`). `step` counts accepted actions; the native budget ends the episode at 480. `done` becomes true when the fight ends: boss death, your death, or the native budget. `steps_remaining` is `None` because the service adds no cap beyond the native limit.

The 14 actions: `move_forward`, `move_left`, `move_backward`, `move_right`, `light_attack`, `strong_attack`, `heal`, `backstep`, `roll_forward`, `roll_left`, `roll_backward`, `roll_right`, `left_click`, `right_click`. Pass the current `step` as `expected_step`. An unknown action or stale step raises `ValueError` without executing anything; call `observe()` before choosing your next move if a response was lost. A single `observe()` costs nothing; every accepted action advances the fight.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
