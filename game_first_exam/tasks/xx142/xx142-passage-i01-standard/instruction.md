# xx142-b2.exe · passage

Reach the exit of native level 3. Exit contact scores 1, otherwise 0.

## Rules and controls

You control a circular player in a sequence of 13-second loops. One movement command or `wait` advances one tick (1/20 second). Send `U`, `D`, `L`, `R`, `UL`, `UR`, `DL` or `DR` to move 5 units on each selected axis. Walls and closed doors block the player, who has radius 10 and can slide along edges.

At tick 260 the loop rewinds automatically. Send `back` to rewind early. This costs one decision and adds no movement tick. Every rewind restores the current level and starts the player and all ghosts together. The last four attempts on this level become ghosts. They repeat their actual displacements, including pauses, even if a door is now closed. The player acts first, then ghosts from oldest to newest. A ghost disappears and releases its switches on the tick after its last recorded movement.

Contact with a switch or exit requires center distance strictly below 25. When the first occupant touches a switch it flips each target door. A `momentary` switch flips them again when the last occupant leaves. A `toggle` stays flipped until another entry after release. A `single` triggers only once per loop. Reaching the exit takes priority over the loop timeout. It ends this exam immediately. Rewinding never restores the shared decision or time budget.

## Observations and feedback

Positions are `[x, y]` with x increasing rightward and y downward. The observation gives the current `level`, `start`, `exit`, `player`, one-based `attempt`, elapsed `tick`, and the number of levels `cleared` out of `total`. Each entry of `walls` connects consecutive points. Doors have a `name`, a blocking `line` and an `open` flag. Switches have an `id`, location `at`, `type`, target door names in `targets` and a `pressed` counter (nonzero when engaged). The `ghosts` list gives each recorded attempt's position `at`, duration `ticks` and `active` flag.

The observation's `status` changes from `PLAY` to `WIN` on full completion, including on the last allowed decision. The outer `done` flag also becomes true when a budget expires.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 1040 decisions across all loops. You cannot reset the exam. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("wait", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 110 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
