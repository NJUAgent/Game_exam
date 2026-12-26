# SlimeVolleyGym · Pixel match

You control the right slime against the computer on the left. Make the ball land in the left court. Each side starts with five lives.

## Rules
- One live match, no reset or undo. Your Python program may play in a loop. Save your main script at `/app/output/gen.py` for the record.
- Play advances only on actions. Stop when `done` is true. A match ends at zero lives on either side or 3,000 frames. The last frame counts.

## Scoring
Each landing costs that side one life. Add +1 for a left landing and −1 for a right landing (total −5 to +5). To win, finish the match ahead. Ending your session early or timing out preserves the current score but earns no win.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
print(game.spec()["action_schema"]["enum"])
obs = game.observe()  # current frame, no action spent
print(obs["step"], obs["done"])  # 0 False at the start
game.save_image(obs, "/app/output/view.png")

# Example only. One accepted action spends one frame.
# if not obs["done"]:
#     obs = game.step("left", expected_step=obs["step"])
```

### Observations
`observe()` and `step()` each return one 168×84 RGB PNG in `obs["observation"]["image_png_base64"]`. Inspect the saved image or decode it in your program. No numeric score or reward is returned.

Coins show spare lives (yours upper right, opponent's upper left). Four coins mean five lives. Zero coins can mean one life left or elimination. A scoring frame already shows the ball back at center.

### Actions and feedback
- `left` moves toward the net and `right` toward the outer wall. Horizontal input lasts one frame and works in midair. You stay on your half.
- `jump` jumps straight up. `left_jump` and `right_jump` combine movement and jump. You can only take off from the ground. Contact hits the ball automatically.
- `idle` gives no input. The ball stays still for the first 30 frames of each serve, including the opening. Players can move and frames count.

Reuse the returned `step` (actions taken). `steps_remaining` is `None` even with the frame cap. An unknown action or stale step raises `ValueError` without spending a frame. After a stale step or lost response, call `observe()` before acting again.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

Additional rules for this task (stricter than the above): Use only the live match and general-purpose tools. Do not use pre-existing task-specific controllers, reference trajectories, or pretrained SlimeVolley weights.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1200 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
