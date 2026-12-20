# Wolf Ridge Snowboard · traverse

Ride the entire slope on seed 42. Aim for 5,000 metres and 64,000 native points.

## Rules and controls

Ride solo on a snowboard. A run starts on the open slope. Every 650 m the terrain changes to ridge, forest, steep and back to open. Avoid trees, rocks, animals and avalanches. The ridge drops away beyond the central lane. Snowboard motion has inertia. A fall costs health, stalls the board, then the rider normally gets up. Health recovers over time and hearts can restore it. Zero health leads to game over.

## Controls

Each action advances up to 0.30 seconds of riding. Pick a literal string from the action schema. Use `coast` to release all buttons. Otherwise concatenate an optional direction (`left` or `right`), an optional jump action (`tap` or `jump`) and optional `grab`, in that order. For example, `leftgrab` holds left and grab. Unspecified keys are released.

- On snow, steer to change lateral velocity. In the air, steering spins the board.
- `tap` presses jump for one frame then releases it. `jump` holds the key through the decision. Consecutive holds keep it pressed. Holding in the air initiates a backflip. Release before landing to align the board.
- Holding `grab` in the air adds trick points. Land upright to bank the score. Linked landings build a combo multiplier.

## Observations and feedback

Read `distance` (whole metres), `x` (metres right of centre), `speed` (forward), `vx` (right), `vy` (up), `height` above snow, `pitch` and `yaw` in radians. Velocities use metres per second. `half_width` marks the approximate flat part of the current `stage`. Each entry of `objects` has [kind, absolute x, metres ahead, radius or width parameter, height]. Heights for coins and hearts are above snow. Kicker positions indicate the approach edge. Objects cover up to 90 m ahead, 2 m behind and 23 m either side of the centre. `avalanche` is metres behind or null.

`points` = distance + 10 per coin + cumulative `tricks`. `best` is the highest single banked trick award including any multiplier. Other fields include `combo`, `coins`, rounded-down `hp`, `grounded`, `crashed`, `crashes` and `over`.

## Scoring

Ride until native game over or the 650-decision safety limit. Recoverable crashes cost health and play continues. Reaching either target never ends a run. Score = 0.45 × min(distance / distance target, 1) + 0.55 × min(points / points target, 1). The native points include distance, ten points per coin and banked tricks. The game keeps earned score after the last crash. Public cutoffs use the same formula on the last sealed state. The observation includes `target`, `performance` and `status` (PLAY or OVER). Reward is the change in performance. Only full credit sets success. Stop on `done`.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 650 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
You have 150 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
