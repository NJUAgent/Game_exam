# Coop Mining · Find a mining partner

Four miners pursue iron. Find the miner who can help you extract gold. Control one miner through the Python client. Maximize your own points in a single episode.

## Rules

- Gray iron pays 1 point to the miner who hits it. Yellow gold flashes after the first hit. Two different miners must hit the same gold deposit within a three-step window to earn 8 points each. A lone hit pays nothing.
- Your score is `100 * min(1, native_return / 433)`. Reaching **433** points counts as success and gives full credit, but does not end the episode. Partial credit uses your total when play stops.
- Each accepted action advances all six miners by one step. There is no reset. Stop when `done` is true (native end, 1,000 actions or timeout). The last accepted action counts. Planning and reading the view use wall time but do not advance play.
- Run your own code; a single tool call may loop over many actions. Observations go to your program. Print or save what you want to inspect. No file submission is required.

## Client (`/app/game_client.py`)

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()                     # Read the action enum and target without taking a step.
obs = game.observe()                   # Read the current state without advancing play.
game.save_image(obs, "/app/output/view.png")
if not obs["done"]:
    obs = game.step("MINE", expected_step=obs["step"])  # Syntax example; use the latest step.
    print(obs["step"], obs["steps_remaining"], obs["observation"]["native_return"])
```

## Observations

`observe()` and `step()` return one view in `obs["observation"]`:

- `image_png_base64`: an 88×88 RGB PNG, 11×11 tiles of 8×8 pixels. Your miner is at zero-based row 9, column 5, facing the top. NumPy and Pillow are installed.
- `ready_to_mine`: beam charge from 0 to 1 (fully charged). Charge updates before firing on each step.
- `reward`: points earned on the latest step. `native_return`: your cumulative points.

## Actions and feedback

Pass one string from `spec["action_schema"]["enum"]`. `FORWARD`, `BACKWARD`, `STEP_LEFT` and `STEP_RIGHT` attempt a one-tile move relative to your facing. `TURN_LEFT` and `TURN_RIGHT` rotate in place. `NOOP` waits one step. `MINE` fires straight ahead up to three tiles, stopping at the first ore. After firing, you can fire again three steps later. Attempting to fire too soon still uses a step.

Use the returned `step` for the next call. If a response is lost, call `observe()` to check progress before acting again. The service clock starts on `observe()` or the first accepted action, not `spec()`. When monitor data is available, `time_left_s` already accounts for session time spent before that call.

## External material
Use only the supplied materials and installed tools. Do not obtain external solutions, demonstrations or trained policies.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 3600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
