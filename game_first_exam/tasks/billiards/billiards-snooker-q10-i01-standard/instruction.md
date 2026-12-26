# Billiards · Snooker · question 10

**Task.** Pot object balls and position the cue ball in its ellipse.

## Rules
- Use the Python client. Read the table as often as needed. Only a shot moves the balls.
- **One accepted shot, no practice, undo or reset.** Even a miss ends the episode. Stop when `done` is true.
- The live shot is graded. No file is required. Finishing or timing out without a shot scores zero.

## Scoring
- Earn 3 points per non-cue ball potted on this stroke, including colors that return to the table. Potting the cue ball earns 0. There are no foul deductions or required pot order.
- Independently, earn 1 point if the cue ball's final center is inside or on the ellipse.
- Add the earned points to get `raw_points`. Your score is `min(raw_points / 4, 1)`. A score of 1 means full success.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
obs = game.observe()                     # read only
print(spec["geometry"], obs["step"], obs["done"], obs["observation"])

# Supply five integers of your choice. Uncommenting submits your ONLY shot.
# if not obs["done"]:
#     action = f"shoot {angle:08d} {power:07d} {side:+07d} {vertical:+07d} {elevation:07d}"
#     result = game.step(action, expected_step=obs["step"])
#     print(result["done"], result["observation"]["score"])
```

### Observations
Distances are in meters from table center. `geometry` gives `ball_radius`, ball-center limits ±`x_limit`, ±`y_limit` along straight cushions and `pockets` (each an `[x, y]` pair).

`observation` is a dictionary, with no image. It includes `paper`, `safety_task`, the `cue_ball` ID and `balls` with `id`, center `x`, `y` and `on_table`. Ball 0 is white. IDs 1–6 are yellow, green, brown, blue, pink and black. Higher IDs are reds. Ignore balls already off the table when aiming. Potted colors (1–6) return to the table before final positions are checked. Each ellipse in `target_zones` has center (`x`, `y`), horizontal and vertical radii `rx`, `ry` and eligible ball `ids`.

### Actions and feedback
Send `shoot ANGLE POWER SIDE VERTICAL ELEVATION` as one string. Use single spaces and zero padding as above. All ranges are inclusive.

| Integer | Range | Effect |
| --- | --- | --- |
| `angle` | 0–6283185 | Microradians from +x toward +y. |
| `power` | 1–5240000 | Strike speed in millionths of m/s. Off-center hits and elevation reduce initial table speed. |
| `side`, `vertical` | −450001 to +450001 each | Tip offsets in millionths of a ball radius. Include a sign even for zero. With a level cue, positive side gives clockwise spin viewed from above. Positive vertical gives topspin, negative gives backspin. |
| `elevation` | 0–1256637 | Microradians above the table, 0 for a level cue. |

If the offset vector length exceeds 450001, it is scaled to 450000. **This still spends the shot.**

`observe()` and `step()` return one snapshot with `time_left_s`, `step`, `steps_remaining`, `done` and `observation`. Before shooting, `step=0`, `steps_remaining=1` and `score` is `None`. After the balls settle, `step=1`, `steps_remaining=0` and `done=True` even on failure. Read `observation["score"]` for the point breakdown, `raw_points`, `max_points`, `exam_fraction` and `full_points`.

Invalid format, out-of-range fields or a stale step raise `ValueError` without spending a shot. After rejection or a lost reply, call `observe()`. To retry the exact same request, pass the same nonempty `request_id` (up to 80 characters) with the same action and step. Submit only if still at step 0 and not done.

## External material
Use installed tools and the public client. Do not obtain ready-made solutions, hints, demonstrations or policies for this task.

Additional rules for this task (stricter than the above): Use the public game client and visible observations for interaction. You may model or search shots offline using visible information. Do not probe hidden endpoints or try to read protected simulator state, task assets, reference strokes, scoring evidence, or credentials. Do not modify the evaluation environment, its records, or its time and resource limits.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
