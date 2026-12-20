# Rainwormhole · room17

Reach the native exit of room 17 in a single life. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

Use one lowercase action string per decision. left, right, wait, jump, jumpleft, jumpright and grab hold that input for 10 frames. tapleft and tapright last 2 frames. A horizontal input turns you immediately. For another jump or grab, release that key for at least one decision. Hold jump to sustain height. Grab toggles carrying the closest light crate within 34 pixels. Dropping inherits your velocity. A held crate can shield you.

cold:ANGLE and warm:ANGLE track a pointer relative to the moving horn or tail pivot for 12 frames without pressing movement keys, then click. Use degrees clockwise in world coordinates. 0 points right, 90 down, 180 left, 270 up. Angles range from 0 to less than 360 with up to two decimals, e.g. cold:315.5. Facing right, the cold horn tracks roughly -110 through 20 degrees, the warm tail 50 through 200. Facing left mirrors these sectors horizontally. Outside the sector the joint relaxes toward its default. Aim from the articulated tip, which is offset from your center. Aim lag, gravity and momentum continue during these actions. Small angle changes matter over long distances. The pointer defaults to 300 degrees during ordinary movement.

Only = tiles accept portals. A failed shot removes the portal of that color. Both colors must be active. Entry from the exposed side rotates velocity and multiplies it by 1.12 with a 17 px/frame cap. Falling through a floor portal can build launch speed. Portals also redirect light beams. Each portal shows tile cx,cy and outward normal nx,ny. The field | clears portals and resets crates. # is solid. Avoid ^ spikes, moving patrols, beams and falling off the map. A button B under a player or loose crate, or a beam routed from L to receiver R, opens gates G. Heavy crates cannot be grabbed.

The 26 by 14 grid has 24-pixel cells, with x increasing right and y down. Player, crate and patrol positions are top left. Player size is 17 by 20. face is 1 for right and -1 for left. vx and vy are pixels per frame. holding is a crate index or -1. exit is the center at foot level. The native exit triggers within 15 horizontal and 24 vertical pixels of that point. Room advancement stops on first success. Any native death or out-of-bounds reset ends the attempt.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 30 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("tapright", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 180 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
