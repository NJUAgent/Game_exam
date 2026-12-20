# Mini Golf Mania · bend

Sink the ball on Sunny Creek & Midway Bend (hole 1, par 3) in as few strokes as possible. You have at most 6 strokes. A birdie or better earns 1, par earns 0.8, and one, two or three strokes over par earn 0.6, 0.4 or 0.2 respectively. An unfinished hole earns zero. The reward arrives when the ball drops. Only full credit counts as success.

## Rules and controls

Each decision advances 0.25 seconds of game time, stopping early on a sink. While `mode` is `aiming`, send `putt D P` with integer degrees D from 0 to 359 and pullback P from 6 to 100 percent. Use single spaces and no leading zeros. Send `wait` to let the ball roll or time a shot. A putt during `moving` acts like wait. After a launch you can loop on wait until `mode` changes, always checking `done`. The course closes on a sink or when the last allowed stroke comes to rest. No reset.

Coordinates are [x, height, z] in metres. Aim clockwise from north. 0 goes toward decreasing z, 90 toward increasing x, 180 toward increasing z and 270 toward decreasing x. The map lists tiles from tee to cup as [type, start, end] along the track centre. The first and last points are tile centres. A turn follows an arc. Most lanes have about 5.2 m of playable width between rails. The cup is the centre of the rim. The ball must drop into the cup to score. Fast shots can skim over it. The obstacles list gives visible bumper, booster and water positions. Each windmill entry gives its hub and rotor angle in radians. Four blades turn at 1.15 radians per second.

Pullback is nonlinear. The launch impulse is 0.18 times (exp(2.6 * P / 100) - 1) / (exp(2.6) - 1). Above 85 percent, add `maxPowerDriftDegrees * (P - 85) / 15` to the chosen angle to predict the current release direction. The drift varies with game time. Water and cliff falls return the ball to its previous lie and the stroke still counts. `lastShot` gives actual launch data and `trace` samples the latest motion. The observation includes the stroke counter, its limit and the ball velocity in metres per second.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 240 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("wait", expected_step=state["step"])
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
