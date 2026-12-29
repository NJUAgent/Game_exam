# KAtomic — Original 83

Clear as many distinct puzzles as you can in one session. Start on level 1. You may inspect any level, skip it, come back, and improve your program throughout the run.

## Rules

- Use a program to control the game through `GameClient`. One program may issue many commands. Your workspace and deadline are shared across all 83 levels.
- Recreate the target using every piece. The whole pattern may be translated but not rotated or reflected. Identical symbols are interchangeable.
- The first native win on each level earns one clear. Score is `100 * distinct clears / 83`. Unfinished levels and repeat wins earn no credit. Ties favor an earlier last first-clear, then fewer accepted commands (including navigation and blocked slides).
- There is no command cap. Restarting a level does not reset the session, the clock or your clears. No submission file is required.

## Client

```python
from katomic_client import GameClient

client = GameClient()
print(client.spec()["action_schema"])   # grammar, no command spent
print(client.levels())                  # level number -> new, visited or completed
print(client.progress())                # current level, clears, step, done and service time left
view = client.observe()                  # current state, no command spent
state = view["observation"]
print(state["level"], state["board"], state["target"])

# Syntax examples only. Each call advances the global command number once.
if not view["done"]:
    view = client.step("0 0 R", expected_step=view["step"])
if not view["done"]:
    view = client.select_level(2, expected_step=view["step"])
```

## Observations

`board` has 15 rows of 15 characters. `#` is a wall, `.` is empty and each other symbol specifies a piece including its bond orientation. `target` is a smaller rectangular pattern with dots for gaps. Coordinates start at the top left.

`level`, `moves` and `solved` describe the displayed board. `last_solved` is the level just cleared by the last command (including a replay), otherwise null. `completed` lists first clears in order, `visited` lists opened levels, `level_count` is 83 and `total_moves` counts actual slides across all visits.

## Actions and feedback

- `step("X Y D", expected_step=...)` slides the piece in column X, row Y (0–14) up, down, left or right (`U`, `D`, `L`, `R`) until blocked. Selecting an empty cell, wall or blocked piece spends a command without moving anything.
- `skip()` (`SKIP`) opens the next uncleared level in numeric order, wrapping at 83. A win does this automatically: the returned board normally belongs to a different level. Check `last_solved` and `level` before continuing a sequence.
- `select_level(n)` (`SELECT n`, 1–83) resumes an unfinished board. Revisiting a solved board lets you replay from its opening. `restart()` (`RESTART`) restores only the current opening. Navigation methods accept `expected_step`; if omitted they query the latest step first.
- Use the outer `step` for the next command, including after switching levels. `steps_remaining` is null. Malformed commands and stale step numbers are rejected without advancing. If a reply is lost, call `observe()` before continuing. Stop on `done` (all levels cleared or the session ended).

## External material
Use only the materials already available in your container. Do not search for or download solutions, demonstrations, or policies. External network access is limited to the model API.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 3600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
