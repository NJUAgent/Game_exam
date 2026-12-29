# BurrTools — Pelikan Burr

Disassemble all 7 interlocking pieces. Start with one assembled group; the puzzle is solved when each piece is in its own group.

## Rules

- Use `GameClient` from a program. Your program can compute with the voxel coordinates and make multiple calls in order.
- You have 400 well-formed commands, with no reset or undo. Nothing moves while you wait. Pieces can translate along the grid axes; they cannot rotate.
- Score = `100 * (final number of groups - 1) / (7 - 1)`. A legal split increases the group count by one. Slides alone do not score. No submission file is needed.

## Client

```python
from game_client import GameClient

client = GameClient()
print(client.spec()["action_schema"])   # exact command format
obs = client.observe()                 # does not spend a command
state = obs["observation"]
print(state["groups"], state["origins"], state["voxels"])

# Syntax example only. Each command returns the updated observation.
if not obs["done"]:
    obs = client.step("slide 0,1 +X 2", expected_step=obs["step"])
    print(obs["observation"]["last_action"], obs["step"], obs["done"])
```

## Observations

- `voxels[i]` is piece `i`'s list of occupied `[x, y, z]` cells in its current fixed orientation. Add `origins[i]` to every cell to get the piece's coordinates in its group. Piece IDs start at zero.
- `groups` partitions the IDs. Only pieces in the same group can block one another; positions of different groups are independent.
- `moves` counts accepted slides and splits. `solved` is true only when every group is a singleton. The outer `steps_remaining` and `time_left_s` report the simulator budgets.

## Actions and feedback

| Command | Effect |
|---|---|
| `slide IDS DIR N` | Translate the selected pieces together by `N` cells (1–32). No selected piece may hit an unselected piece in the same group anywhere along the path. |
| `split IDS DIR` | Separate the selected pieces as a new group, only if they can slide indefinitely in `DIR` without hitting the rest of their group. The coordinates in the two resulting groups stay unchanged. |

`IDS` is a comma-separated list with no spaces; use distinct IDs from one group and select less than the whole group. `DIR` is `+X`, `-X`, `+Y`, `-Y`, `+Z` or `-Z`.

`last_action` is `moved`, `blocked`, or `invalid_group` (`null` at the start). Blocked moves and invalid selections with well-formed commands spend one command without changing the puzzle. Syntax errors are rejected without spending a command. If a response is lost, call `observe()` before deciding what to do next.

Stop at `done`; use `solved` to distinguish completion from an ended budget. A split on the last command still counts.

## External material
Use only the materials already available in your container. Do not search for or download solutions, demonstrations, or policies. External network access is limited to the model API.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
