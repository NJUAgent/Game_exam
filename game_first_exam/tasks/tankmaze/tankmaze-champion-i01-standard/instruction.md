# Tank Maze Duel · champion

Play a full match on Crossroads against Veteran and maximize your share of the points. At the native finish your score is your points divided by the combined points. A 0–0 finish earns zero. For an unfinished match divide by the larger of 10 and the combined points. A 10–5 finish earns 2/3, a 5–10 loss earns 1/3 and stopping at 1–0 earns 1/10.

## Rules and controls

Green is player zero. Each action holds an input for up to one simulated second. Use idle or concatenate one optional movement (W forward or S reverse), one optional turn (L left or R right), and optional F for the game fire button, in this order. Turning lasts the first 12 of 60 frames. A scored point ends an action and the native intermission runs automatically.

The grid uses # for walls, * for hazards, 1 and 2 for spawns. Coordinates increase right and down. players entries are [x,y,heading in clockwise radians from right,ready]. projectiles entries are [x,y,vx,vy,owner,bounces,seconds left]. points and against show the scores, clock the remaining live seconds. A native match ends after 120 seconds of play or ten points. The observation shows score_share, the current score if play stopped now. Step rewards are changes in this share. Continue until done. Only a final share of 1 counts as full success.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 155 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("W", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 210 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
