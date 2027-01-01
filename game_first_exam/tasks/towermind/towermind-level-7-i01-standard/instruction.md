# TowerMind · Defend the base

You command the defenders in an original TowerMind level. Read the player camera to see the roads, the base and the available tower sites.

**Task.** Defend the base until the game ends. Minimize enemies reaching it.

## Rules
- **Drive the game with a program.** Use the Python client to read the image and submit actions.
- **One episode.** There is no reset or undo. Stop when the client returns `done=true`.
- **Store your controller.** Keep the main control script in `/app/output/`.

## Scoring
Each remaining base health point at game over is worth 5 exam points (maximum 100). Each enemy reaching the base costs one health point. The base starts with 20 health. Finish with at least one health point to win. Wave progress, native rewards and action validity are reported separately and do not affect your score.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient(url="http://sim:8000", startup_timeout=120)
obs = game.observe()
game.save_image(obs, "/app/output/frame.png")
# Wait for one native decision, reusing the returned step each time.
obs = game.step("0 0 6", expected_step=obs["step"])
```

### Observations
The observation is a 512 × 512 RGB PNG. `observe()` returns the latest frame without advancing time. Open the saved PNG with your image viewing tool to inspect roads, tower sites and changes after an action. `spec()` describes the input format. `done` reports whether the episode ended.

### Actions and feedback
Submit `x y action_type` using coordinates in [-3, 3] relative to the map center. These are game coordinates on the ground plane. The saved PNG uses pixel coordinates from its top-left corner.

| Type | Action |
|---|---|
| 0, 1, 2 | Build an archer, magician or knight tower |
| 3, 4 | Upgrade or sell a tower |
| 5, 6, 7 | Move a knight assembly point, wait or send reinforcements |
| 8, 9, 10 | Move the hero, activate the hero skill or increase hero health capacity |
| 11 | Display tower range |

Each accepted command advances one decision and returns the next image. If a response is lost or a step number is stale, read the latest observation before choosing a new action.

### Invalid input

Malformed commands and out-of-range coordinates (for example, `4 0 0`) are rejected before a decision is taken. Retry with the current step and a new request ID for the corrected action. A well-formed action that the game cannot perform, such as building on an unavailable site, still advances one native decision. Its error does not directly subtract exam points.

## External material
The network is open. You may install packages and use public tools, general game-playing methods and pretrained controllers. Document what you use. Do not look up solutions to this specific task. Read game state only through the documented client.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 2400 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

When you stop or reach the wall-clock limit, the same game continues with wait actions until game over. Check /run/rcb-limits/usage.json for your remaining decision time.
