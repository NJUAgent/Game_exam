# Black Box · Variable ball count

Find the concealed balls by firing beams through the box, then mark and check a consistent placement.

## Rules

- Drive the game with Python. Your program may execute multiple actions in a loop.
- You have one 20×20 board, no reset, and at most 420 actions. Stop when `done` is true.
- Native completion scores 100 (`normalized_score = 100 × success`); otherwise you score 0. The live game is graded. No submission file is required.

## Client (`/app/game_client.py`)

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()  # Read-only: legal commands and the action budget.
print(spec["action_schema"], spec["max_steps"])
obs = game.observe()  # Read the current snapshot without spending an action.
print(obs["step"], obs["done"])
print({k: v for k, v in obs["observation"].items() if k != "image_png_base64"})
game.save_image(obs, "/app/output/board.png")  # Optional 512×512 native board image.

# Example syntax only. Choose your own action from the current board.
# obs = game.step("probe 0", expected_step=obs["step"])
```

### Observations and actions

`observation.width` and `height` give the board size. Coordinates are zero-based from the top-left, x increasing right and y increasing down. Each observation includes one 512×512 PNG in `image_png_base64`.

- `probe PORT` fires a beam. `ports` is indexed clockwise from 0 at the leftmost top port, excluding corners. `None` means untested, `"H"` a hit, `"R"` a reflection and matching integers the two ends of a transmitted beam.
- A ball directly ahead absorbs the beam, taking priority over diagonals. A diagonal ball at entry reflects it. Inside, look diagonally forward-left first, then forward-right: turn 90° away from the first ball found and check again before advancing. A beam returning to its entrance reflects.
- `mark X Y` toggles a guess. `marks` lists current `[x, y]` guesses. `ball_range` gives the inclusive lower and upper bounds on their count for checking.
- `check` wins if the placement is in range and reproduces all beam outcomes, even if another layout would also work. A rejected check can highlight a counterexample in `check_feedback` (port indices) and continue. Checking outside the range (including on an empty board), checking again before changing a rejected state, or probing a known port can leave the board unchanged **but still costs one action**.

Each accepted command consumes one step and returns an updated snapshot. Waiting does not advance the board. Read `observation.native_status` for 1 (solved), 0 (ongoing) or -1 (native failure); the corresponding native rewards are +100, 0 and -100. Solve on the last allowed action and it counts. A budget ending can also set `done`; stop then. Track `steps_remaining` and `time_left_s`. If a response is lost or the step number is stale, call `observe()` before acting again.

## External material
Use supplied tools and the public client. Do not obtain hidden state, reference trajectories or external solutions.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 900 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
