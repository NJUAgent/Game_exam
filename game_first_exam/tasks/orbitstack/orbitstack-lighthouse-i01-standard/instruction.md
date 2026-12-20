# Celestial Lighthouse · lighthouse

Complete native level 12 by placing all 15 blocks and passing the final stability test. No block may touch the core. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

Blocks fall inward toward the center (0,0). Use a click string R@A, where R is an integer radius from 100 through 479 and A is an integer angle from 0 through 359 degrees. Use no spaces or leading zeros. Angles increase clockwise from right, so 90 points down and 270 points up. For example, 240@270 attempts a block directly above the planet. A piece must overlap the outer disk of radius rim and avoid overlaps with the core, supports and existing blocks. Inward motion then starts. Aim above a support or another block. An unsupported piece may fall into the core and end the run.

Use cw or ccw to rotate the current piece 30 degrees clockwise or counterclockwise over five frames. The default orientation follows the radial direction with a small native offset. Rotation resets on a new piece. A click advances 110 frames even if the placement was rejected. The wait action advances 30 frames. The final placement automatically continues until the native stability timer resolves. Each command consumes one decision.

placed and total count blocks. current and next identify the available shapes. turn_angle is the extra rotation in degrees. supports and blocks are arrays of polygon outlines with points [x,y], positive x to the right and positive y downward. Long outlines are sampled. The spin array lists support speeds in radians per frame, positive counterclockwise. The central red core is dangerous even when a support partially covers it. result is 0 during play, -1 on failure and 1 on a completed level.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 15 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("240@0", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 64 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
