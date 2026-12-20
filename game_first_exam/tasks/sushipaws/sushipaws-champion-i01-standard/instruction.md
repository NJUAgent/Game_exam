# Sushi Paws · champion

Play a full round against all three rivals on seed 46. Your final place earns 50, 20, 10 or 0 points for first through fourth. Add your percentage of all four scores, capped at 50 points. For example, second with a 25% share earns 45/100. Before the round ends, only the share counts, multiplied by elapsed ticks divided by 4501. You must eat at least one scoring dish to earn any points, even if a random bonus awards points.

## Rules and controls

You play Miso (cats[0]) against three native AI cats. The 75-second round starts after the countdown. Each decision advances 15 ticks at 60 Hz (0.25 seconds). The game finishes on tick 4501, so use decision 301 to close a full round. Play until the official finish to earn placing points. There is no restart.

- Use wait for no directional input or d0 through d15 for a direction. For dK the (x,z) vector is (cos(K*pi/8), sin(K*pi/8)). Right is d0, down d4, left d8, up d12. You may append +dash and then +eat, either or both. For example d4+dash+eat moves down, attempts a dash at the start and a bite on tick 15. wait+eat preserves your facing. A missed bite costs only the time spent.
- cats shows positions, velocities, facing (radians from +z towards +x), score and remaining effect times. Move at 3.7 units/s with inertia inside radius 3.95. Dash gives a brief 2.5x speed boost with 2.2s cooldown. Plates circulate from +x towards +z at 0.18 radians/s on radius 5.25. Each entry in plates is [x,z,name or null,base value]. Aim for the rim and intercept before rivals do.
- A bite takes the closest available dish within 1.7 units (2.5 with magnet) whose direction has dot product above 0.1 with your facing. You move slowly while busy for 1.1s. Credit arrives about 0.65s after the grab. A grab without time to finish the bite earns nothing. bite records the last completed bite [tick,name,total score,chain].
- Golden is worth 300. Other scoring dishes are worth 50 to 180. Eat the same kind again within 4s for multipliers of 1, 1.25, 1.5, 2 and then 2.5. chain is your current streak, last its category, left the time left to extend it and best the highest streak. Wasabi breaks your chain and costs 5s of control. Catnip increases speed for 15s. Neither counts as sushi or awards points, even if the plate has a nominal value.
- Timed power-ups can grant speed, double points (lucky), extended reach (magnet), a rival slowdown or 500 points. This last bonus does not count as eating Golden. rank is one plus the number of rivals strictly ahead. The observation includes round_score on a 0–1 scale. Step rewards are changes in round_score. Only 1 counts as full success.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 301 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("d4+eat", expected_step=state["step"])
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
