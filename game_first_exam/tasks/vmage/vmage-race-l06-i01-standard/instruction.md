# V-MAGE · Race L6

**Task.** Drive the car to the trophy in the overhead view. Avoid barriers and boundary walls.

## Rules
- Use only the public Python client below for game information. Do not access private files, hidden state, the simulator or verifier directly. Do not modify the game. Your program can act in a loop. Leave your main control script at `/app/output/gen.py`.
- The game waits between accepted actions. Thinking and tool calls still consume your time budget. One scored episode. No reset, restart or undo. Stop when `done` is true.

## Scoring
Trophy contact earns **100 points**. A crash ends play. Without the trophy you earn **0**. Contact uses bounding rectangles, so visible outlines need not touch. Trophy contact wins even if a barrier is hit in the same update. Play ends on a win. Ignore on-screen retry or advance prompts.

The frame counter starts at 1 and stops movement at 100. The game checks **before** each update, so the next request can end play without moving.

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
`FORWARD` accelerates along the car's heading. `BACKWARD` brakes forward motion and can reverse the car. `LEFT` and `RIGHT` steer while speed decays. The car can turn in place at rest. Steering reverses when backing up.

Each accepted action repeats for up to 3 game frames. `step` counts accepted actions, not frames. `steps_remaining` is `None`. A final screenshot can predate the last update. `done` signals the end of play, regardless of score.

Unknown actions and stale `expected_step` values raise `ValueError` without advancing play. After a stale step or lost reply, observe again before acting.

## External material
In public-network runs you may use general documentation and packages. Do not obtain task-specific hints, solutions, reference actions or replays.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
