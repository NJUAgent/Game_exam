# ViZDoom · Deathmatch

**Task.** Earn as much native return as possible in a single-player arena. Monsters spawn during play. Move over supplies to collect them. Death ends the episode.

## Rules
- One episode, no reset or undo. Stop when `done` is true. At most 4200 game tics. See Time limit for the separate wall clock.
- Control the live game through the public Python client. You may loop over actions. Save the control scripts you run under `/app/output/`. Do not access scenario assets, hidden state, other instances or task-specific solutions.
- The game advances only on actions, at 35 tics per game second. Each action holds its inputs for `tics` (positive integer, default 1). You get only the last snapshot. An episode end or deadline can cut an action short.

## Scoring
Each kill adds a monster-specific reward to the native return. The kill count alone does not determine your score.

The suite uses `R / (R + (7/3) * 6.40)`, where `R = max(0, native return)`. A return of 6.40 gives 0.30 (30 on a 100-point scale).

The report multiplies this 0–1 score by 100 (`score_0_100`) and keeps the native return separately.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
print(spec["binary_buttons"], spec["delta_buttons"])
obs = game.observe()                       # spends no tics
print(obs["step"], obs["done"], obs["time_left_s"])
data = obs["observation"]
if data["frame_available"]:
    print(data["game_variables"])
    game.save_image(obs, "/app/output/view.png")

# Example only. This would spend one action and one game tic.
# if not obs["done"]:
#     obs = game.step("noop", expected_step=obs["step"], tics=1,
#                     deltas={"TURN_LEFT_RIGHT_DELTA": 3.0})
```

### Observations
When `frame_available` is true, `image_png_base64` holds one 320×240 first-person RGB PNG. Inspect the saved image or process it in code. `game_variables` gives `HEALTH`, `ARMOR`, `KILLCOUNT`, the current weapon ID (`SELECTED_WEAPON`) and its ammo (`SELECTED_WEAPON_AMMO`). A terminal observation may contain only `frame_available: false`.

### Actions and feedback
Join buttons from `binary_buttons` with `+` in the listed order. `SPEED` modifies movement. With `STRAFE`, turn buttons move sideways. Weapon selection depends on inventory and can take time. Movement and turning may initially be delayed.

Optional `deltas` apply every tic, even with `"noop"`. Use finite decimal values with up to 64 digits on either side of the decimal point. Omitted axes default to zero.

| Axis | Positive | Negative | Input per tic |
|---|---|---|---|
| `LOOK_UP_DOWN_DELTA` | Up | Down | Degrees, limited by pitch |
| `TURN_LEFT_RIGHT_DELTA` | Right | Left | Degrees |
| `MOVE_LEFT_RIGHT_DELTA` | Right | Left | Sideways movement input, affected by momentum and obstacles |

`"noop"` presses no buttons but spends tics. Both `observe()` and `step()` return the fields above and `steps_remaining` (always `None`). `step` counts accepted actions, not tics. `done` signals the end of play. Rewards and success are omitted.

Pass the latest `step` as `expected_step`. An invalid command or stale step raises `ValueError` without advancing play. If a reply is lost, call `observe()` before acting again.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
