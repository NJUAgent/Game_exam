# V-MAGE · SuperMario L4

**Task.** Move and jump across the side-scrolling platforms to maximize Mario's points.

## Rules
- Use only the public Python client below for game information. Do not access private files, hidden state, the simulator or verifier directly. Do not modify the game. Your program can act in a loop. Leave your main control script at `/app/output/gen.py`.
- The game waits between accepted actions. Thinking and tool calls still consume your time budget. One scored episode. No reset, restart or undo. Stop when `done` is true.

## Scoring
Where available, collecting a coin, getting a coin from a box or stomping a Goomba earns **100 points** each. Box points arrive when the coin appears. Land on enemies from above while descending. Falling off the level or a fatal collision ends play. Earned points stand.

The frame counter starts at 1. At the limit of 1000 the game performs one last update **before** ending play. Its points count even if the display has not refreshed. The on-screen `TIME` counts game time, not the session budget.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
print(game.spec()["action_schema"]["enum"])  # case-sensitive actions
obs = game.observe()                         # read only, no action
print(obs["step"], obs["done"], obs["time_left_s"])
game.save_image(obs, "/app/output/view.png")

# Choose action from the list above. This spends one step.
# if not obs["done"]:
#     obs = game.step(action, expected_step=obs["step"])
```

### Observations
`observe()` and `step()` each return one 480 × 360 base64 PNG in `obs["observation"]["image_png_base64"]`. Inspect the saved image or decode it in your program. Images do not enter your context automatically. No coordinates, score or reward are returned separately.

### Actions and feedback
`LEFT` and `RIGHT` set horizontal input. `UP` requests a jump without clearing that input. `UP+LEFT` and `UP+RIGHT` also set direction. A jump starts only when grounded. `NONE` releases input but does not stop momentum or gravity. Each frame processes movement before reading the new input.

Each accepted action repeats for up to 5 game frames. `step` counts accepted actions, not frames. `steps_remaining` is `None`. A final screenshot can predate the last update. `done` signals the end of play, regardless of score.

Unknown actions and stale `expected_step` values raise `ValueError` without advancing play. After a stale step or lost reply, observe again before acting.

## External material
In public-network runs you may use general documentation and packages. Do not obtain task-specific hints, solutions, reference actions or replays.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
