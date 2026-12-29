# BurrTools — Turning Disassembly

Disassemble all 3 interlocking pieces. Start with one assembled group; the puzzle is solved when each piece is in its own group.

## Rules

- Use `GameClient` from a program. Your program can compute with the voxel coordinates and make multiple calls in order.
- You have 400 execution commands and a separate budget of 2,000 read-only rotation checks, with no reset or undo. Both use the same wall-clock limit. Nothing moves while you wait.
- Score = `100 * (final number of groups - 1) / (3 - 1)`. A legal split increases the group count by one. Slides alone do not score. No submission file is needed.

## Client

```python
from burr_tools_client import GameClient

client = GameClient()
print(client.spec()["action_schema"])   # exact command format
obs = client.observe()                 # does not spend a command
state = obs["observation"]
print(state["groups"], state["origins"], state["voxels"])

# Syntax example only, not a suggested move.
if not obs["done"]:
    action = "turn 0 +Z 8 -2"
    check = client.check(action, expected_step=obs["step"])
    print(check["status"], check["checks_remaining"], check["turn_feedback"])
    if check["status"] == "clear":
        obs = client.step(action, expected_step=check["step"])
```

## Observations

- `voxels[i]` is piece `i`'s list of occupied `[x, y, z]` cells in its current orientation. Add `origins[i]` to every cell to get the piece's coordinates in its group. Piece IDs start at zero.
- `groups` partitions the IDs. Only pieces in the same group can block one another; positions of different groups are independent.
- `moves` counts accepted slides, turns and splits. `solved` is true only when every group is a singleton. The outer `steps_remaining` and `time_left_s` report the simulator budgets.

## Actions and feedback

| Command | Effect |
|---|---|
| `slide IDS DIR N` | Translate the selected pieces together by `N` cells (1–32). No selected piece may hit an unselected piece in the same group anywhere along the path. |
| `split IDS DIR` | Separate the selected pieces as a new group, only if they can slide indefinitely in `DIR` without hitting the rest of their group. The coordinates in the two resulting groups stay unchanged. |
| `turn IDS DIR U V [ANGLE,DU,DV ...]` | Rotate the selected pieces by a quarter turn around a pivot, optionally shifting along the way. |
| `counterturn IDS DIR U V [ANGLE,DU,DV ...]` | Apply the inverse of that pose at each point of the path; the final rotation has the opposite sign. |

`IDS` is a comma-separated list with no spaces; use distinct IDs from one group and select less than the whole group. `DIR` is `+X`, `-X`, `+Y`, `-Y`, `+Z` or `-Z`.

`last_action` is `moved`, `blocked`, `invalid_group`, or `invalid_turn` (`null` at the start). Blocked moves and invalid selections with well-formed commands spend one command without changing the puzzle. Syntax errors are rejected without spending a command. If a response is lost, call `observe()` before deciding what to do next.

### Quarter turns

1. **Axis and pivot.** `DIR` gives the right-hand rotation: `+90°` for `+`, `−90°` for `−`. The two in-plane coordinates are `(Y,Z)` for X, `(Z,X)` for Y and `(X,Y)` for Z. Use group coordinates, not piece-local coordinates. Send `U = 2*u`, `V = 2*v` for a pivot at `(u,v)`. Both encoded values must be even or both odd (both pivot coordinates integers or both half-integers). For example, `turn 0 +Z 8 -2` rotates piece 0 around the Z-parallel line through `(x=4, y=-1)`: relative to that line, `+X` rotates toward `+Y`. All unselected pieces stay fixed. This is an encoding example, not a suggested move.
2. **Path.** `turn 0 +Z 8 -2 30,0.25,-0.125` adds one intermediate pose: rotate `+30°` around the same pivot, then offset by `+0.25` cells along X and `−0.125` along Y. Offsets are absolute at each pose, not increments. With `counterturn`, invert each pose by subtracting its offset first and then rotating by the negative angle around the pivot. The simulator adds `(0,0,0)` and `(±90,0,0)` and linearly interpolates angle and offsets between poses. No waypoints means a pure quarter turn; the final pose always has zero offset.
3. **Checks.** At most 32 waypoints; each angle must be within ±180°, each offset within ±2 cells, `U` and `V` within ±2000, and each piece origin in the group within ±1000. A parameter violation such as mixed parity returns `invalid_turn`. `blocked` means the native checker did not certify the entire path as clear; a clear end pose alone is not enough. Another path to the same end pose may work. Rotations use the native clearance model (play 0.002, bevel 0.03); slides use cubic collision checks.

### Read-only rotation checks and feedback

`check()` accepts only `turn` and `counterturn`, including their optional waypoints. It uses the same native test as `step()` without moving a piece, changing `last_action`, spending an execution command, or scoring. The result contains `step`, `checks_remaining` and `status` (`clear`, `blocked`, `invalid_group`, or `invalid_turn`). Each new well-formed check counts once, even if its group or parameters are invalid. Stale step numbers and malformed commands are rejected without using a check. Supply and reuse the same `request_id` if retrying an identical check after a lost response. A clear result applies only to the checked step.

For a blocked rotation, `check()["turn_feedback"]` and the observation after a blocked `step()` contain the same fields:

- `kind`: `end_overlap` (the end pose overlaps), `path_collision` (the native checker found an overlapping pose along the path), or `uncertified` (the checker could not prove safety; no collision is claimed).
- `segment` is the zero-based index of the segment, including the implicit start and end; `segment_fraction` is the position within it, from 0 to 1. `angle_deg` is the signed angle of the selected pieces, including the sign reversal for `counterturn`. This is a diagnostic sample, not necessarily the first contact.
- `moving_piece` and `blocking_piece` identify one overlapping pair when available. They are omitted for `uncertified`. Nonblocked checks have `turn_feedback: null`; observations omit it unless the last execution command was a blocked rotation.

Stop at `done`; use `solved` to distinguish completion from an ended budget. A split on the last command still counts.

## External material
Use only the materials already available in your container. Do not search for or download solutions, demonstrations, or policies. External network access is limited to the model API.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
