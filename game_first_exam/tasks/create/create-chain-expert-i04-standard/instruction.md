# CREATE · CREATE-ChainExpert

You play the CREATE physics puzzle on the native clvrai/create simulator. The frozen Chain JSON level extends the native CREATE marker mechanics with one intermediate marker goal and one intermediate target goal; exact coordinates are not disclosed, the live image shows the arena and the extra validator records the event order.

**Task.** In the hidden CREATE Chain level, make the marker ball pass its intermediate marker goal, then make the target pass its intermediate target goal, and finally reach the final goal; use at least two valid tool placements.

## Rules
- Use a Python program to control this episode. You can call the client repeatedly in one execution. Inspect the returned data with your tools.
- You have one episode, no resets or undo, and up to 25 accepted actions. Success on the final action counts.
- Leave your main control script at `/app/output/gen.py`. The live episode determines the score.

## Scoring
Meet all of the following requirements for 100 points. Otherwise the score is 0. Get the target to the goal with at least 2 valid tool placements. The marker ball must hit the target by the time the target reaches the goal. Reach the marker subgoal, target subgoal and final goal in that order. Events in the same step count as ordered. An accepted action that the engine counts as invalid or blocked (including a collision) consumes a step and disqualifies the run.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
print(game.spec()["action_schema"])
obs = game.observe()  # Read without advancing the game.
if not obs["done"]:
    data = obs["observation"]
    print(data["tools"], data["placed_tools"])
    game.save_image(obs, "/app/output/current.png")
    # Syntax example only. Choose your own action.
    obs = game.step("7 0.25 -0.1", expected_step=obs["step"])
    print(obs["step"], obs["done"], obs["time_left_s"])
```

### Observations
The 336x336 RGB arena render is encoded as `image_png_base64` with `image_height` and `image_width`. The `tools` list contains 19 choices with `index`, `tool_id`, `type`, `label`, `angle`, `length`, `elasticity` and `extra`. Use the inventory index, not the global ID. Check `steps_left` and `placed_tools` after each action.

### Actions and feedback
Submit one string `"<index> <x> <y>"` with single spaces, a nonnegative integer index from the inventory and two plain signed or unsigned decimal numbers in [-1, 1] (no plus sign or exponent). The origin is the center, x increases to the right and y upwards. Select the `no_op` entry with valid coordinates to wait. It advances physics without placing a tool.

Each accepted action advances one decision and returns one new snapshot. Waiting consumes time but does not advance the game. Read `step`, `steps_remaining`, `time_left_s` (seconds), `observation` and `done`. The snapshot does not include a numeric reward. Stop when `done` is true, which happens when the target first reaches the goal (even with insufficient tools), the native level ends, or the action or time limit is reached.

A malformed action, an out-of-range choice or a stale step raises `ValueError` without advancing the game. After a lost response, call `observe()` before deciding what to do next.

## External material
Work offline using supplied materials, installed tools and the permitted game interface. Do not obtain solutions or reference trajectories.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
