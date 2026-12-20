# VVVVVV · needle

Climb and descend five narrow shafts in turn. Time the crossing of 14 horizontal patrols and reach the upper-right trinket. Cross the nine gates in order and collect the trinket. Each gate earns 0.1 once. The trinket earns the final 0.1 only after all nine gates. Dying or collecting a trinket ends play. On death or budget exhaustion you keep earned credit.

## Rules and controls

Each action holds a horizontal direction for two native frames. A flip is pressed on the first frame and released on the second. Gravity reverses when the player is in contact with the relevant surface. Momentum continues after release. Tiles are 8 by 8 pixels, in row-major order: # solid, . empty, ^ and v spikes. Pixel positions use top-left origin. Velocity, ground/roof contact counters (positive = in contact), gravity (0 down, 1 up), goal position and moving entities [x,y,w,h,vx,vy] are observed every decision. The native engine checks hazards and trinkets after each frame.

The observation lists inclusive gate rectangles in order as [left, top, right, bottom] in pixels. The native position [x,y] must enter the next rectangle alive on either frame of an action. passed counts gates, progress is the score from 0 to 1, and reward is the increment. Stop when done.

The guards move along one axis and reverse at the walls. Their initial velocity is zero until the first simulation update. You can use wait to observe the opening movement. The observation gives their positions and velocities after every decision.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 150 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
