# Golden Hour Skatepark · transfer

Free skate for up to 120 decisions. Aim for 275,000 banked points overall and 225,000 in your best settled combo.

## Rules and controls

Skate solo in Pro mode, starting from rest. The first bail ends your attempt. There is no automatic riding, assisted landing, reset or second run.

## Controls

Each decision holds a set of keys for 0.15 s (18 ticks at 120 Hz). Use `coast` to release everything. Otherwise concatenate up to one word from each group in order, leaving out unused groups. For example, `leftpush` steers while pushing and `rightflip` presses right and flip. A repeated key stays down until you omit it.

- Direction — `left` or `right`. Steer on the ground, spin frontside (FS) or backside (BS) respectively in the air, and adjust balance while grinding. Release in time to line up the board with travel or its reverse. A sideways landing can cause a bail.
- Drive — `push` or `brake`. Hold push for repeated strokes. Braking slows you down. During a Manual these keys counter positive or negative balance respectively.
- Trick — `crouch`, `flip`, `grind` or `manual`. Hold crouch and release to ollie. A fresh flip press pops a flip from the ground, exits a grind with a flip or attempts a late flip in the air. Release flip before trying again. The most recently pressed direction or drive key still held selects the flip. Left or none gives Kickflip, right gives Heelflip, brake gives Pop Shove-It and push gives Tre Flip. For a simultaneous press, the last applicable key in push, left, brake, right wins.
- Hold manual while rolling faster than 0.6 m/s on flat ground, then release. It scores after more than 0.35 s. Hold grind in the air close to a rail or ledge near the peak or on descent. Approach across it for a slide or along it for a 50-50. A catch replaces any unlanded flip. Once locked, coast to slide along the feature, pop off or ride off the end. A grind scores on exit.

## Scoring

Choose any route and tricks. Each award increases the multiplier by one. The pending value is the sum of base points multiplied by the number of awards. More than 1.15 seconds of idle riding settles the combo. Air, grinds, manuals and kickturns reset the idle clock.

Each settled combo contributes its native value to total. The largest settled combo is best. Score = 0.65 × min(total / total target, 1) + 0.35 × min(best / best target, 1). Pending points do not count. A bail ends the run and preserves earlier settlements. Reaching a target does not stop play. Each step rewards the change in score. Full credit requires both targets.

## Park and observations

Vectors use [x, y, z] in metres with y up. You start at [9, 0, 3] facing north (negative z). The flat rail runs from x=4 to 10 at z=-12.3, height 0.36. West of it, the long ledge runs from x=-10 to 0, height 0.45. The nw curb runs from x=-22.5 to -17.5, height 0.32. Both have edges at z=-12 and -12.6. Beyond the rail to the north is a raised platform near z=-19.4. Other park features remain active.

Read `position`, `velocity` (m/s), `speed`, `nose` (unit vector), `mode`, `held`, `events`, `air` (seconds airborne), `spin` (radians), `flip`, `grind`, `style`, `manual`, `balance` and `hold` (seconds in the current grind or manual). The board can be moving backwards. Check velocity when aiming.

`line` and `pending` are the active combo and its value. `idle` is the banking clock in seconds. `last` and `banked` show the latest completed combo. Each award gives [name, base points, feature or null, duration in ticks for grinds and manuals]. `best` is the highest banked value. `total` accumulates all settlements in `banks`. Check `target`, `performance`, `status` (PLAY or BAIL) and the client’s `done` flag.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 120 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
You have 105 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
