# Cube Composer · triple

Choose from 14 transformations per level to match two pairs of walls, then two sets of three walls. Each of four levels is worth one quarter. An unfinished level earns zero. A match earns 70% of its share plus 30% times the shortest possible program length divided by the final program length. Undo removes an edit from that length but still costs a decision. Progress survives the decision or time limit.

## Rules and controls

Each wall is a list of columns from left to right. Each string lists cubes from bottom to top. Y, R, C, O and B mean yellow, red, cyan, orange and brown. Read observation.initial, current and target as parallel lists of walls. Choose an identifier from observation.available (a map from IDs to effects). Each transformer applies once to all current walls. Substitutions scan bottom to top, without overlap or rescanning new cubes. Remove empty columns. A stable partition preserves order inside both groups. The level advances automatically when every wall equals its target, resetting the program for the next level. Observation.level is one-based, levels is the total, cleared counts finished levels and program lists the current edits. Use 'undo' to drop the latest edit on the current level. An unavailable transformer, undo on an empty program or an output taller than 16 cubes in any column leaves all walls unchanged. All such attempts and undo consume a decision. The decision budget spans all levels. Observation.minimum is the shortest possible program length for the current level. Observation.score records the cumulative fraction earned so far.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 46 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Choose a valid action string before advancing.
# state = game.step(action, expected_step=state["step"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 46 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
