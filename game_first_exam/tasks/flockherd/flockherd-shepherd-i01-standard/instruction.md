# Get the Flock Outta Here · shepherd

Enter the northern pen. At the same time have at least 8 sheep found, at least 6 following and at most 0 lost. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

Herd 13 scattered sheep on the main map. Each decision holds one direction for 1 to 9 complete hops. Use w for north, a for west, s for south, d for east, followed by one digit, e.g. w6. One unobstructed hop travels about 0.8 tile. Collisions with sheep and walls can shorten it or push you sideways.

Positions are [x,y] in tiles, increasing right and down. terrain is a 23 by 23 window with top-left tile origin. Floor a position to find its tile. Dots are walkable. # blocks movement, and ! kills upon landing. Avoid moving within 3 tiles of anyone listed in npc, which starts a side mission and ends this attempt. To enter the pen, come within 2 tiles of its center. Reaching it ends the episode even with too few sheep.

sheep lists all living sheep. Each sheep within 8 tiles of you joins your following count and moves toward you when 4 or more tiles away. They can fall behind, collide and die. found counts distinct sheep ever recruited, including any subsequently lost. lost counts deaths. The starting flock first reacts on the first action. Goals are checked at the end of each action or when play stops. Exceeding the loss allowance or dying ends the attempt.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 24 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("w3", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 112 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
