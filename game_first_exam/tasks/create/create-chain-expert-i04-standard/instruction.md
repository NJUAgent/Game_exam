# CREATE · CREATE-ChainExpert

**Task.** In Chain, have the blue marker reach its intermediate goal, then the red target reach its own intermediate goal, then the red target reach the final green goal. Marker contact with the red target is optional.

## Rules
- Control the puzzle with a Python program. Read observations through the client and submit one action per decision. Inspect the returned data with your tools.
- You have one episode, with no reset or undo. Stop at `done`. A goal can precede the end of the episode.
- Leave your main control script at `/app/output/gen.py`. Your live episode determines the score.

## Scoring
Earn 100 points for completing the full chain and 0 otherwise. The first marker subgoal, target subgoal and final goal events must occur in that order. Ties within one accepted step count as ordered. Missing a subgoal or reaching the final goal too soon earns 0. There is no minimum number of tools. Native incremental rewards are summed separately. An invalid or blocked placement in the engine consumes a decision and subtracts 0.01 from that step's reward. It does not disqualify the episode.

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
The `observation` dictionary contains one 84x84 RGB image as `image_png_base64`, plus `image_height`, `image_width`, `tools`, `steps_left` and `placed_tools`. The 40 inventory entries are sampled at reset and stay fixed. Each has `index`, `tool_id`, `type`, `label`, `angle`, `length`, `elasticity` and `extra`. Submit the inventory index (0 through 39).

### Actions and feedback
Send `"<index> <x> <y>"` with single spaces, a nonnegative integer index and two finite decimal numbers (optional minus sign, no exponent, 40 characters total at most). The engine clips coordinates to [-1, 1]. The origin is at the image center. Positive x goes **left** in the mirrored image and positive y goes up. Index 0 is `no_op`. It advances the simulation without placing a tool.

Each accepted decision advances 40 physics ticks and returns a snapshot with `step`, `done`, `observation`, `time_left_s` (seconds) and `steps_remaining` (None because there is no extra service cap). The snapshot omits numeric reward. The native episode lasts at most 31 decisions. It can end earlier when motion stops or a ball goes out of bounds under the level rules. A valid goal on the last decision counts. Waiting uses wall time but does not advance physics.

A malformed command, unknown index or stale step raises `ValueError` without advancing physics. After a lost response, call `observe()` before deciding what to do next.

## External material
Work offline using supplied materials, installed tools and the permitted game interface. Do not obtain solutions or reference trajectories.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
