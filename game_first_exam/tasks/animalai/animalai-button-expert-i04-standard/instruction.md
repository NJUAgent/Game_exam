# Animal-AI ? AnimalAI-ButtonExpert

You control an embodied agent in the native Animal-AI Unity environment. The custom YAML arena contains a native SpawnerButton that spawns a GoodGoal at a frozen location and a red BadGoal decoy; camera, rays, position, velocity and health are exposed.

**Task.** In the frozen Animal-AI arena, press the SpawnerButton (which spawns the GoodGoal) and then collect the spawned green goal without collecting the red BadGoal.

## Rules
- **Drive the agent with a program.** Use the Python client to read the camera image, native raycasts, position/velocity/health and task progress, then submit one discrete action. Your program may run many decisions in one execution.
- **No reset or undo.** You get one episode. Stop submitting actions when `done` is true.
- **One action = one native decision.** Each accepted action advances the Animal-AI simulator by one decision step. The decision budget is 1500 actions (one episode, 600 s wall clock).
- Find and press the yellow/blue SpawnerButton to spawn the green GoodGoal, then collect the spawned goal; avoid the red BadGoal. The verifier requires the button interaction event to occur before goal collection. You have up to 1500 decisions.
- **Actions.** Submit one of the enum names: `noop`, `left`, `right`, `forward`, `forward_left`, `forward_right`, `backward`, `backward_left`, `backward_right`. These map to the native Animal-AI 3x3 movement/turn `MultiDiscrete` action tuple. For example `forward_left` curves while moving forward.
- The service records your live episode and grades it. Leave your main control script at `/app/output/gen.py` for the record.
- **Nothing is put into your context automatically.** Observations come back as a Python dictionary containing the camera PNG, raycasts, motion state and progress; what you print, inspect and store is your code's decision.

## Scoring
You earn **100 points** if the agent has pressed the button (button interaction event) before collecting the spawned green goal, with no bad reward. Any other outcome, including budget/timeout, an illegal action or a bad reward, earns **0 points**.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
spec = game.spec()                            # interface settings
print(spec["action_schema"])                  # the 9 action enum names
print(spec["reset_budget"])                   # 0: no resets

obs = game.observe()                          # current snapshot without spending an action
print(obs["step"], obs["done"])
if not obs["done"]:
    data = obs["observation"]                 # image + rays + motion + progress
    print(data["image_height"], data["image_width"])
    print(data["position"], data["velocity"], data["health"])
    print(data["goal_collected"], data["bad_collected"])
    # save the image for inspection if helpful:
    # game.save_image(obs, "/app/output/current.png")

# Replace "forward" with a chosen enum action:
# obs = game.step("forward", expected_step=obs["step"])
# print(obs["step"], obs["done"])
```

### Observations
`observation` holds `image_png_base64` (a live camera PNG, 84x84 RGB), `image_height`, `image_width`, `rays` (100 native raycast distances), `position` ([x,y,z]), `velocity` ([x,y,z]), `health`, `steps_left`, `goal_collected`, `bad_collected`, `max_elevation`; Hard additionally exposes `checkpoint_passed`, Expert exposes `button_reached`, and Medium exposes `min_elevation`. No hidden YAML coordinates, button position or reward spawn position are exposed.

### Actions and feedback
Each `step()` applies one native Animal-AI decision and returns the next snapshot with the same fields as `observe()` (`observation`, `step`, `done`, `steps_remaining`, `time_left_s`). `step` counts accepted decisions; the native episode is capped at 1500 decisions. `done` becomes true when the objective succeeds, a native reward/termination ends the episode, or the budget is exhausted. `steps_remaining` is `None` because the service adds no cap beyond the native limit.

An unknown action name or stale step raises `ValueError` without executing anything; call `observe()` before choosing your next move if a response was lost. A single `observe()` costs nothing; every accepted action advances the simulator.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
