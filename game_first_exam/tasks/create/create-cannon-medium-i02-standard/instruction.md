# CREATE ? CREATE-CannonMedium

You play the CREATE physics puzzle on the native clvrai/create simulator. The native Cannon scene contains a fixed cannon, a marker ball, a target ball on a short floor, walls and the goal; the image shows the live layout.

**Task.** Make the marker ball hit the red target ball and then guide the target to the green goal in the native CREATE Cannon level, using at least two valid tool placements.

## Rules
- **Drive the puzzle with a program.** Use the Python client to read the rendered image and tool inventory, then submit tool placements. Your program may run many placements in one execution.
- **No reset or undo.** You get one episode. Stop submitting actions when `done` is true.
- **One action = one native placement.** Each accepted action is one native CREATE step. The placement budget is 20 actions (one episode, 600 s wall clock).
- **Action format.** Submit a string `"<tool_index> <x> <y>"`, where `tool_index` is an index into the `tools` list in the observation and `x`,`y` are normalized coordinates in [-1, 1]. The native `no_op` tool can be used to let the physics run without placing a tool. An accepted action that places a tool must be legal: out-of-range, overlapping or colliding placements count as invalid/blocked and disqualify success.
- Place at least 2 real tools (the `no_op` wait tool does not count).
- The marker ball must hit the red target ball before the target reaches the goal.
- The service records your live episode and grades it. Leave your main control script at `/app/output/gen.py` for the record.
- **Nothing is put into your context automatically.** Observations come back as a Python dictionary containing the live image and tool metadata; what you print, inspect and store is your code's decision.

## Scoring
You earn **100 points** if the target reaches the goal after the marker hit it, at least 2 valid tools are placed, and no invalid/blocked placement occurs. Any other outcome, including budget/timeout or an illegal placement, earns **0 points**.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
spec = game.spec()                            # interface settings
print(spec["action_schema"])                  # action format: "<tool_index> <x> <y>"
print(spec["reset_budget"])                   # 0: no resets

obs = game.observe()                          # current snapshot without spending a step
print(obs["step"], obs["done"])               # accepted placements so far and whether the episode ended
if not obs["done"]:
    data = obs["observation"]                 # image + tools + steps_left
    print(data["tools"])                      # frozen tool inventory and parameters
    print(data["steps_left"], data["placed_tools"])
    # save the image for inspection if helpful:
    # game.save_image(obs, "/app/output/current.png")

# Replace with a chosen tool index and placement from the observation:
# obs = game.step("7 0.25 -0.1", expected_step=obs["step"])
# print(obs["step"], obs["done"])
```

### Observations
`observation` holds `image_png_base64` (a 336x336 PNG of the live native CREATE arena), `image_height`, `image_width`, `tools` (ordered list of objects with `index`, `tool_id`, `type`, `label`, `angle`, `length`, `elasticity`, `extra` parameters), `steps_left` and `placed_tools`. The tool list is the full frozen inventory for this episode; its order defines legal `tool_index` values.

### Actions and feedback
Each `step()` applies one native CREATE placement and returns the next snapshot with the same fields as `observe()` (`observation`, `step`, `done`, `steps_remaining`, `time_left_s`). `step` counts accepted actions; the native budget ends the episode at 20. `done` becomes true when the objective succeeds, the native physics ends, or the budget is exhausted. `steps_remaining` is `None` because the service adds no cap beyond the native limit.

An unknown action format, out-of-range coordinate/tool index or stale step raises `ValueError` without executing anything; call `observe()` before choosing your next move if a response was lost. A single `observe()` costs nothing; every accepted action advances the environment.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
