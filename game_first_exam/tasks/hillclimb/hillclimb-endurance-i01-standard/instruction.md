# Hill Climb Racing Env · endurance

Drive 500 metres along the course without crashing. Each multiple of 20% of the target reached earns 0.2. The final checkpoint requires the driver to be alive. Progress at the limit counts.

## Rules and controls

Send one string per decision. Each of gas, reverse or coast holds that pedal for up to six native 60 Hz ticks. Gas drives forward and pitches the nose up. Reverse brakes or drives backward and can correct pitch. Coast disengages the motor. Head contact or falling off the track ends the run. Native prolonged lack of progress can truncate it. Reaching the target alive stops the race immediately, including on the last permitted decision.

The observation contains chassis_position [x,y] in metres with x right and y down, velocity [vx,vy] in m/s, unwrapped nose-up pitch in radians and pitch_rate in rad/s. chassis_angle is pitch in degrees modulo 360 in a one-element list. wheels_speed contains two wheel joint speeds in rad/s and on_ground holds their contact flags. road lists nearby [x,y] terrain samples in metres at 0.5 m spacing. metres is the native farthest whole-metre progress from spawn, target the finish distance, ticks the native frame count and crashed the failure flag. The step reward is the sum of the engine's distance and driving rewards. Only the checkpoints affect the grade.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 350 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("coast", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 240 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
