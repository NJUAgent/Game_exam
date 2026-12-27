# Hill Climb Racing Env · endurance

Drive 500 metres without crashing. Pass the checkpoints at 100, 200, 300, 400, 500 metres. Each earns 0.2 once. Reaching the last one alive gives 1.0, including on your last permitted decision. If you crash on the finish tick, you keep at most 0.8. At either limit you keep the checkpoints earned.

## Rules and controls

Choose one pedal per decision. `gas` drives forward and pitches the nose up, `reverse` brakes or drives backward, and `coast` disengages the motor. These are the engine's three discrete actions. You hold the pedal for six 60 Hz simulation ticks (0.1 s) and cannot switch mid-hold.

A hold ends early if the driver's head hits the ground, the car falls below the screen, or the native stuck timer expires. The engine resets that timer on entry to a different whole-metre multiple of 20 and stops after more than 1,200 ticks without a reset. This exam also ends on the first tick you reach 500 m alive, before the engine's 1,000 m finish.

The native observation gives `chassis_position` [x,y] in metres (right and down), `chassis_angle` [nose-up degrees modulo 360], `wheels_speed` in rad/s and `on_ground` contact flags. Both wheel arrays list the rear wheel first.

The exam adds `velocity` [vx,vy] in m/s, unwrapped nose-up `pitch` in radians, `pitch_rate` in rad/s and `road` with up to 45 [x,y] points at 0.5 m spacing, starting about a metre behind the chassis. `metres` is the farthest whole-metre progress from spawn, `target` the finish distance, `ticks` the native frame count and `crashed` the driver's death flag. The run log sums native rewards over each hold. Only checkpoints affect your grade.

## Client

Write and run a program using the public Python client. Physics pauses between calls while the wall clock keeps running. Each accepted pedal advances one decision. You have 350 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
You have 55 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
