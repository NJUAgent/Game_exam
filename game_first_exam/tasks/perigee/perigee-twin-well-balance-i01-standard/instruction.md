# Perigee — Twin Well Balance

Launch the probe so its center enters the green target circle. Static planets bend the flight with gravity. Choose the initial velocity. The probe has no steering or thrust after launch.

## Rules

- You have up to 32 previews and one actual launch within 33 commands total. The flight ends the task whether you hit or miss. You cannot retry or reset.
- A hit earns 100 points. No launch earns 0. A miss earns `floor(100 * (3*R - d) / (2*R))`, clipped to 0–99, where `R` is the goal radius and `d` is the closest distance between the probe and goal centers during flight.

## Client

```python
from game_client import GameClient

client = GameClient()
obs = client.observe()  # read the layout and budgets without spending a command
if not obs["done"]:
    obs = client.step("PREVIEW 0 0", expected_step=obs["step"])  # syntax example
    print(obs["observation"]["preview"])
# To fly a chosen vector, use "LAUNCH VX VY" with the latest step number.
```

## Observations

- `probeStart` is the initial position. `probe_radius` is the probe's collision radius.
- `goal` has a `position` and `radius`. `planets` contains static bodies with `position` and `radius`. Their gravity strengths are not displayed.
- Positions are objects with `x` increasing right and `y` increasing down. `bounds` gives the inclusive world rectangle. `max_speed` is 116.4 world units per second.
- `dt` is the velocity Verlet step interval in seconds. The game uses softened inverse-square gravity.
- `preview` is the latest preview or `null`. Each point has `tick`, `x` and `y`. The game predicts up to 400 ticks, stopping on a collision or exit. The response samples every 30 ticks plus the last point. Coordinates are rounded to the nearest multiple of 6 world units.
- Check `status`, `previews_remaining` and `shots_remaining` before committing. `last_flight` is `null` until launch. The final observation includes `proximity_score` and the flight's `trajectory` (unrounded `tick`, `x`, `y` at the start, every 30 ticks and at the end). `closest_distance` uses all physics ticks.

## Actions and feedback

Send `"PREVIEW VX VY"` or `"LAUNCH VX VY"` with single spaces. Each component has an optional minus sign, one to three digits before the optional decimal point, and up to six digits after it. The speed is the Euclidean norm of the vector.

After each native physics update, the simulator checks for goal, collision, then out of bounds, in that order. The probe's center within the goal radius counts as a hit. A planet collision uses the sum of the two radii. After 7200 updates without a native outcome, the flight ends with `Flight limit`.

An over-speed preview uses one preview and returns `null`. An over-speed launch spends a command without starting a flight. An extra `PREVIEW` after the preview limit spends a command and returns `Preview limit`. Invalid syntax spends no command. Stop when `done` is true. If a response is lost, call `observe()` to recover the current state.

## External material
Use only the materials already available in your container. Do not search for or download solutions, demonstrations, or policies. External network access is limited to the model API.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1200 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
