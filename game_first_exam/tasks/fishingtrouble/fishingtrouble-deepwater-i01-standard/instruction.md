# Fishing Trouble · deepwater

Day 4 targets are 310 total gold earned, 3 distinct fish species landed and 283 gold invested in equipment. Maximize your score over 4 days.

## Rules and controls

You start in a boat with basic gear and zero gold. Each day is one cast, dive and arrow challenge followed by the shop. Read `phase` after every decision. Each action is one lower-case string. `wait` lets time pass with all keys released. The game advances at 60 ticks per simulated second.

- **cast**. Press `up` or `down` to use the rotating gauge. When `ready` is true you gain one boost and the needle speeds up. At five boosts or on a press outside the zone you launch with all accumulated boosts, including zero. The zone is between 1.25π and 1.75π radians. `angle` and `spin` are the current angle and radians per tick.
- **dive**. Steer with `left`, `right`, `up`, `down`, `up_left`, `up_right`, `down_left` or `down_right`. The hook drifts with inertia as the camera descends. Collect fish within `radius`. Each boost adds 0.4 seconds of rapid descent. During `boost_time` fish give immediate partial gold and leave the water without counting as landed. Afterwards you have 10 simulated seconds to fill your line. The timer drains faster near the line limit or when full. The final pickup can exceed capacity. Reeling is automatic.
- **arrows**. Read `arrows` as a queue of [species, remaining directions]. Press one direction at a time, starting with the first direction of the first fish. Completing a sequence lands one fish and restores the timer to 8.4 seconds. A wrong direction loses that fish and cuts the remaining time by 20%. Expiry loses all remaining fish. The shop opens automatically and pays for landed fish.
- **shop**. `shop.offers` gives [gear, next level, price]. Use `up` or `down` to move the current selection, wrapping at the ends. `left` or `right` switches between the offers and the two buttons. Check `shop.selected`. Press `use` to buy the selected upgrade, choose `fish` to start the next day or pay `debt` for 15000 gold. Unaffordable purchases do nothing. Line extends reach, pole increases capacity, sinker increases descent speed, hook raises sale prices, magnet widens the radius and shield protects against mines. Levels update immediately. Gear takes effect on the next cast.

A decision holds the chosen keys for 12 ticks in cast, 24 in dive or 6 in arrows and shop, based on the phase after pressing the keys. Automatic transitions run to the next decision. Outside a dive, diagonal inputs use only their vertical component. Keys without a function in the current phase are ignored.

## Observations and feedback

- `x,y` give hook position in pixels rightwards and down from the surface. Fish spawn between x=0 and 400. `fish` lists [species, x, y] within 340 pixels above to 540 below the hook. `mines` lists [x, y] in the same range. A mine can slow descent and release a fish. `depth` is camera depth, `deepest` the greatest rounded hook y during dives, `speed` base descent per tick, `length` the camera limit. You can steer about 155 pixels vertically relative to the camera. `vx,vy` and `ax,ay` describe steering velocity and acceleration per tick.
- `time` is remaining dive or arrow time in simulated seconds. `load` lists unresolved fish. `weight` is the total hooked weight this day. Basic fish weigh 0.2 and sell for 5, Basic2 weigh 0.4 and sell for 14, Eel weigh 1.1 and sell for 40 before the hook multiplier.
- `days` counts completed dives with their arrow challenges. `caught` is total fish landed, `landed` breaks it down by species, `missed` counts failed sequences and `best` is the longest streak of successful sequences within one day. `gold` is spendable cash. `earned` includes both sales and `instant` gold before spending.
- Read the live fractions through `earned`, `species` and `invested` relative to `target`. The current normalized `score` is the sum of those capped ratios weighted by 0.55, 0.20 and 0.25 respectively. Rewards are changes in score. Spending does not reduce revenue. A species counts once its first arrow sequence is completed. Boost kills never add species. Only purchased gear counts as investment.
- You may shop after the last dive. Full credit in the final shop ends play with WIN. Choosing another dive there closes the run with LOSS and preserves partial credit. Earlier mistakes do not end play. A budget cutoff also preserves the current score. Obey the outer `done` flag even if `status` is PLAY.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 355 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
You have 160 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
