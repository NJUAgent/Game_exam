# SlimeVolleyGym · Pixel match with practice

You control the right slime against the computer on the left. Make the ball land in the left court. Each side starts with five lives.

## Rules
- **Practice** starts in A. Restart A or B as often as you like within one shared practice budget (see Time limit). Finishing early also ends practice. Each slot repeats its opening. Use the practice call below even though `spec()` lists zero standard resets.
- **Submit** a standalone Python script at `/app/output/gen.py`. Save a working copy at `/app/output/practice_gen.py` during practice. It is used only if `gen.py` is absent.
- **One scored match** runs only the selected file as `python3 /app/gen.py` in a fresh container. Its seed differs from both practice seeds, so serves and trajectories may differ. Have the script observe and act in a loop until `done`. No scored resets. Keep practice restarts outside the script.
- Play advances only on actions. Stop when `done` is true. A match ends at zero lives on either side or 3,000 frames. The last frame counts.

## Scoring
Only the scored match counts. Each landing costs that side one life. Add +1 for a left landing and −1 for a right landing (total −5 to +5). Finish ahead to win. A tie is not a win.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
print(game.spec()["action_schema"]["enum"])
obs = game.observe()  # current frame, no action spent
print(obs["step"], obs["done"])  # 0 False at the start
game.save_image(obs, "/app/output/view.png")

# Practice only. Discard the current match and start A or B at step 0.
# obs = game.request("/practice/start", {"slot": "B"})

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

## Scored controller
The frozen script gets **240 seconds** in a fresh CPU-only container with 1 CPU, 1 GiB of RAM and up to 256 processes and threads. Its client reports the remaining time in `time_left_s`. Only the game is reachable. The practice time limit below applies to the whole practice session, including restarts.

Submit one regular Python file up to 256 KiB. Bundle all helpers and parameters. The scored container provides the client, standard library, NumPy and Pillow. Write temporary files in `/tmp` or `/app/output` (64 MiB each).

If the selected file is invalid, neither file exists, or the controller stops or times out, `idle` completes the match. The final score includes those frames.
