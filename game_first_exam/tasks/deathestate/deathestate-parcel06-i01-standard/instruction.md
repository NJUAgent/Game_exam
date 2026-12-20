# Death Estate · parcel06

Cover at least 106 grid cells with houses in challenge 6. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

Design roads, then place the incoming houses to reach the requested number of covered cells. Only occupied house cells count. This is an online game. Future requests are hidden. The board is 15 by 15. Coordinates x,y are integers from 0 to 14 without leading zeros, origin top left, positive right and down.

During roads, send "road x,y,x1,y1" to draw a horizontal or vertical line including both endpoints. Starting on a road erases that line. Each road component must reach the outer edge. Send "done" when roads_ready is true. This permanently locks the layout and reveals the first housing request.

During housing, send "rotate" to turn the current request 90 degrees counterclockwise in the displayed grid. Send "put x,y" to align its bounding box's top left with cell x,y. The whole box must fit. Occupied cells must be empty on the board and at least one must share an edge with a road. Holes are transparent. A valid placement consumes the request. Send "skip" to discard a request, up to three times. Actions without effect still use a decision. The episode ends on reaching the target, when no road-adjacent space remains or when a request cannot fit and no skip remains. Only reaching the target gives reward 1.

Terrain and request contain strings of cells, one per row. A dot means empty, R is a connected road, ! is a disconnected road and H is housing. Fields include phase, roads_ready, skips remaining, houses placed, covered cell count, target, challenge number (level), levels, cleared count, status, won and lost.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 68 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("road 0,0,0,0", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 80 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
