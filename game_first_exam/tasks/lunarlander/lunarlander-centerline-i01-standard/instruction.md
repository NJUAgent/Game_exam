# LunarLander · centerline

Land safely. Full credit requires return ≥ 275, absolute final offset ≤ 0.065, approach speed ≤ 0.2, absolute approach tilt ≤ 0.1, fuel used ≤ 1360.

## Rules and controls

Gravity is -9, wind power 10 and turbulence power 1. Take control from the first observed state. Crashes and unfinished flights score zero. Both first contact and a settled landing must fit the decision budget. On a safe landing (+100 terminal reward), earn one point for landing and one per satisfied condition above. Divide by 6 to get the score. Only full credit counts as success.

The state array contains horizontal offset, height, horizontal and vertical velocity, tilt in radians, angular velocity and two leg contacts. Aim between the flags near x = 0. Approach speed is the Euclidean norm of the two velocity fields. Both approach measurements use the last observed state before the first leg touches ground, even after a bounce.

Send one string per step. Use "0" to coast, "1" for the left thruster, "2" for the main engine or "3" for the right thruster. The main engine costs 10 fuel units per step and a side thruster costs 1. Excess usage affects the fuel check only, with no engine cutoff. Read `return` for cumulative native reward and `fuel_used` for usage since taking control. Stop on `done`.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 345 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
