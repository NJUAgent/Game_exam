# Animal-AI · AnimalAI-ButtonExpert

You control an embodied agent in the native Animal-AI Unity environment. The custom YAML arena contains a native SpawnerButton that spawns a GoodGoal at a frozen location and a red BadGoal decoy; camera, rays, position, velocity and health are exposed.

**Task.** In the frozen Animal-AI arena, press the SpawnerButton (which spawns the GoodGoal) and then collect the spawned green goal without collecting the red BadGoal.

## Rules
- Use a Python program to control this episode. You can call the client repeatedly in one execution. Inspect the returned data with your tools.
- You have one episode, no resets or undo, and up to 1500 accepted actions. Success on the final action counts.
- Leave your main control script at `/app/output/gen.py`. The live episode determines the score.

## Scoring
Meet all of the following requirements for 100 points. Otherwise the score is 0. Collect the GoodGoal (native step reward >= 0.5) without collecting a BadGoal (native step reward <= -0.5). Approach the SpawnerButton and collect the green goal it spawns. Your horizontal distance to the button must have fallen below 1.7 units by the goal step. The proximity flag alone does not imply that a goal spawned.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
print(game.spec()["action_schema"])
obs = game.observe()  # Read without advancing the game.
if not obs["done"]:
    data = obs["observation"]
    print(data["position"], data["steps_left"])
    game.save_image(obs, "/app/output/current.png")
    # Syntax example only. Choose your own action.
    obs = game.step("noop", expected_step=obs["step"])
    print(obs["step"], obs["done"], obs["time_left_s"])
```

### Observations
The 84x84 RGB camera image is encoded as `image_png_base64` with `image_height` and `image_width`. The observation also contains `rays` (100 flattened native sensor values for five ray directions), `position` and `velocity` (x, y, z with y up), `health`, `steps_left`, `goal_collected`, `bad_collected` and `max_elevation`. Use `button_reached` to check proximity.

### Actions and feedback
Choose one of `noop`, `left`, `right`, `forward`, `forward_left`, `forward_right`, `backward`, `backward_left` or `backward_right`. A combined action moves and turns during one native decision. Even `noop` advances physics.

Each accepted action advances one decision and returns one new snapshot. Waiting consumes time but does not advance the game. Read `step`, `steps_remaining`, `time_left_s` (seconds), `observation` and `done`. The snapshot does not include a numeric reward. Stop when `done` is true, which happens when Unity terminates or truncates the episode, or the action or time limit is reached.

A malformed action, an out-of-range choice or a stale step raises `ValueError` without advancing the game. After a lost response, call `observe()` before deciding what to do next.

## External material
Work offline using supplied materials, installed tools and the permitted game interface. Do not obtain solutions or reference trajectories.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
