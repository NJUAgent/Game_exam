# Non-Mewtonian Cat · board04

Clear levels 1, 6, 2, 3, 5, 8, 9, 7, 4 in order with one shared move budget. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

Collect all growth and shrink items, then get the head to the spiral exit. Use up, down, left or right to move one cell. Body segments follow the preceding segment. You cannot move into a solid cell or any part of your body, including the tail. A blocked move still costs one decision. Growth adds one segment and shrink removes one. Shrinking at length one ends the attempt. After moving, the body falls together until any segment is supported by terrain or an uncollected item. Touching a hazard or falling into the void ends the attempt. Victory is checked during movement, including falling. No undo or retries.

Coordinates are [x,y], with the top left at [0,0], x increasing right and y down. Terrain contains row strings with 0 for air, 1 through 4 for solid ground, 5 for the exit and 6 for a hazard. Air extends beyond the board, with a void below row 10. Body is ordered head to tail. The grow and shrink arrays give remaining item positions. The observation also reports level, levels, cleared count, status, won and lost. Collecting all items and reaching the exit advances automatically to the next listed board without spending another move. The decision budget is shared. A fatal move ends the entire attempt. Reward is 1 only on clearing the last board. Stop at done.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 138 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("up", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 45 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
