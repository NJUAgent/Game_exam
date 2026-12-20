# Hot Property · containment

Save as much property as possible through level 3 on seed 45. Earn up to 50 points for property. Divide the value saved by the larger of €60 million and the sum of saved, lost and currently burning values, then multiply by 50. Earn up to 30 points in proportion to fires extinguished, reaching 30 at 18 fires. Add 10 points at level 2 and another 10 at level 3. Native failure forfeits only the level points. You must pour water and register at least one extinguished fire to earn credit.

## Rules and controls

Fly a helicopter above a housing development. Start at [480, 110] with 100 HP and 200 litres. The bottom floor of a front building is burning. New fires spread between windows and start from airborne embers. The game advances only on actions.

## Flying and dropping water

Each decision lasts 30 native ticks (0.5 game seconds). Join components with `+` in horizontal, vertical, water order. Use at most one direction on each axis. If you move on neither axis, use `wait`.

- Use `left` or `right`, then optionally `up` or `down`. Vertical movement alone is valid. Prefix any direction with `half` for 15 ticks of input or `tap` for 5 ticks. Otherwise hold the direction for all 30 ticks. Examples include `tapleft`, `right+halfdown` and `up`.
- Append `+drop` to pour for the entire action while the bucket has water and is out of the river. Examples include `wait+drop` and `halfleft+tapup+drop`. Dropping costs 1.3 litres per tick (39 per full decision).
- Coordinates are [x, y] in pixels, right and down positive. Each tick velocity becomes 0.9 times its previous value plus 0.32 per held direction. A small wind term adds horizontal drift. Releasing a direction lets the helicopter coast. From rest with no wind, a tap, half press and full press travel about 16, 48 and 96 pixels respectively including later coasting. Bounds are x = 40–920 and y = 60–462.
- A 34-pixel rope hangs below the helicopter. The bucket swings as you move. Aim the stream above a window. Drops inherit some horizontal velocity, drift in the wind and accelerate downwards. Every window they cross gets wet. Wet windows resist ignition for about 4 seconds. Smoke above hot fires damages your helicopter. Fly clear to regenerate HP.
- Descend anywhere along the river. When the bucket centre passes y = 494 it fills by up to 3 litres per tick. Only actual water acquired here counts as `river_litres`. A supply truck enters at 35 game seconds. Once its phase is `waiting`, overlap your bucket with its crate before it leaves about 15 seconds later. The new 240-litre bucket comes full. The net gain from swapping is `supply_gain`.

## Reading the incident report

`heli` and `bucket` give centres. `velocity` is per tick, `height_y` equals the helicopter's y coordinate, `size` is bucket width and height, `swing` is in radians, and positive `wind` blows right. `water` and `capacity` are in litres. `supply.crate` uses top-left x and y plus width w and height h. It is available only while parked.

`fires` lists active windows by ID with centre x and y, width w, height h and heat up to 1. A fire burns out after about 10 seconds at full heat. `buildings` gives [left, width, bottom, floor height, floors, columns] for each block. IDs start at zero, following block order, from the bottom floor up and left to right within a floor. `wet` and `ruins` list window IDs. `drops` samples water positions. Numbers are rounded.

`saved` and `lost` are cumulative property values in thousands of euros. Each extinguished fire adds the flat's value to `saved`, even on repeat visits. A burnt-out flat is permanently lost. The fire crew can help the front row after 40 seconds. Its saves count towards the same native totals. Every 30 seconds the level increases. New fires may appear soon after the last one goes out.

Each burning window includes its price. Their sum is `at_risk`. The current `rescue_score` ranges from 0 to 1. Step rewards are changes in this score. The minima and upper limits in `target` describe full credit. Full credit ends the run immediately. Helicopter failure or loss of at least half the complex also ends play. Stop when the client reports `done`.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 158 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("tapup", expected_step=state["step"])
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
