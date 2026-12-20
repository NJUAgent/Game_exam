# Swing A Cat · expedition

Land grounded and unhooked with x in [43, 45] and y within 0.1 of 15.5. Accumulate at least 2 successful grapple(s) and 25 total attached frames. Raise reach to at least 6 by collecting three-leaf clovers. A single spike hit ends the attempt. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

Every action advances eight physics frames. Use wait, left, right, jump or hook0 through hook15. A hook casts once with angle index times 22.5 degrees counterclockwise from right (hook4 up, hook8 left). When attached any hook releases. Use left and right for momentum. Jump from a platform.

Coordinates increase right and up. Position x,y and velocity vx,vy are in tiles and tiles per frame. terrain is a window of rows from top to bottom with upper left tile (west,north). # is solid, ! spikes. grounded means supported. rope indicates attachment. hooks counts successful attachments and swings counts attached frames. The clovers list holds [x,y,type]. Clover3 adds one to reach. Clover4 finishes the map. Only states after complete actions count for landing. Each trial starts from a designated checkpoint with zero velocity.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 31 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("right", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 50 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
