# Rocks and Diamonds · mine020

Clear cave 020. Collect 12 diamonds and enter the open exit alive. A win scores 1. Any other outcome scores 0.

## Rules and controls

Read the row-major tiles array at y * width + x. The player is [x, y] and needed is the number of diamonds still required. Use up, left, down, right or noop. Each decision advances the native simulation. The cave can change even if the player stays still.

Tiles include 0 empty, 1 diggable dirt, 7 closed exit, 107 open exit, 13 steel, 56 diamond, 105 wall, 106 boulder, 78 butterfly and 79 firefly. Other codes can denote moving objects and transitions. Boulders and diamonds can fall or roll when unsupported. Boulders may be pushed horizontally into space. Avoid contact with enemies. A crushed butterfly can leave diamonds. Allow time for the exit to open after the last diamond.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 265 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
