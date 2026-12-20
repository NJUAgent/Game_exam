# Neverball · corners

Collect 50 in coin value to open the gates and enter one within 60 game seconds. Score 0.7 for finishing plus 0.3 × min(coins / 55, 1), including coin credit on failure.

## Rules and controls

Roll the ball by tilting the floor. A coin adds its value when the ball centre comes within the sum of its radius and 0.15 m of the coin centre. All gates open once the collected value reaches the quota. Enter any open gate with the whole ball inside its horizontal radius and its centre above the base and less than 1.5 m above it. A fall below the course or an expired game clock ends the attempt. A goal on the last physics update counts.

Read the static map in `spec["course"]`. Positions are [x, y, z] in metres. In a top view x increases right, z increases down and y is height. Each solid in `blocks` is [bottom_y, top_y, polygon], with ordered [x, z] vertices. The ball rolls on top surfaces and can bounce off raised edges. Gaps have no support. Each entry of `corners` is [base_position, radius]. The fields `required`, `limit` and `bottom` give the quota, game clock in seconds and fall height.

The current `observation` includes `position` (ball centre), `velocity` in m/s, ball `radius`, `tilt` in degrees along x and z, remaining `items` as [position, value] pairs, total `coins` by value, gate flag `open`, physics `ticks`, and `elapsed` game seconds. Status is PLAY, GOAL, FALL or TIME. The bonus target is in `bonus_target`. For beveled blocks, `bevels` maps block indices as strings to the exact 3D vertices. The polygon gives the footprint.

Send a string such as `"2 -1"` with two integers from -4 to 4 separated by one space. The first sets the x control, the second z. Positive inputs accelerate toward increasing coordinates. Each unit requests 5 degrees of tilt. Tilt responds gradually with a 0.25 s response setting. A neutral command levels the floor gradually and momentum persists. One command runs 15 updates at 90 Hz (1/6 game second) or stops earlier on a terminal event. The game clock advances only during commands. The wall-clock budget under Time limit includes thinking and tool calls.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 360 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
You have 140 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
