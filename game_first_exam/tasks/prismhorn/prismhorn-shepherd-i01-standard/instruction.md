# PRISMHORN · shepherd

Clear 4 waves in one run and earn 2300 active Light. Earn 20% for the fraction of target waves cleared with at least one active Light payout each. Earn 80% for total active Light divided by the target, capped at 100% of this component. Active Light comes from blooms, blights and forged geodes. Automatic wave bonuses count only as spending money. Purchases never reduce your score.

## Rules and controls

Begin in wave 1 with a fresh save. Your horn continuously emits three bands at once. Moving it changes the aim of the entire fan. In play, one action advances 15 ticks at 60 Hz (0.25 game seconds). The world pauses between actions. You cannot restart.

- Start an action with `wait`, `up`, `down`, `left`, `right`, `upleft`, `upright`, `downleft` or `downright`. Each moving axis travels 58 pixels. Prefix a direction with `tap` to move for just the first three ticks (11.6 pixels) and stand still for the rest.
- Optionally append `+narrow` or `+wide` to change spread by 0.075 radians per action, clamped to 0.045–0.34. Then optionally append `+flare` to boost all bands to triple power and 130 extra range above the initial 300 plus REACH upgrades. Examples include `wait+narrow`, `tapup+flare`, `downright+wide+flare`.
- You start with 1 vigour. Flare costs 0.34 per second (0.085 per full action) and stops when vigour reaches 0.06 or less. Vigour refills at the next wave. Width and flare modifiers last the full action even on taps.

## Aim and effects

Coordinates are [x, y] with right and down positive. The horn stays in x=150–560 and y=64–536. The sun at x=-10 moves vertically with y=300+150 sin(0.28 t), where t is `ticks` divided by 60. The central GROW beam continues the line from sun to horn. With clockwise angles in radians from east, UNMAKE aims three spread intervals above GROW (subtract 3 × spread), and CHILL one interval below it (add spread).

- GROW ripens blooms. Each bloom reaching growth 1 pops for at least 7 Light and reseeds. GROW also feeds blights, increasing their size, health and speed.
- UNMAKE removes health from everything it hits. A destroyed bloom reseeds without paying. A defeated blight pays at least 6 Light. Blights enter from the right and head for the nearest bloom to eat it.
- CHILL slows blights and can inhibit bloom growth. Any number of objects can be illuminated at once. The strongest effects occur close to the horn on a beam's centreline. The distance projected along the beam must lie between 8 and the current reach. The perpendicular tolerance is the object's radius (15 for blooms) plus 6 plus 1.2% of projected distance. Strength falls linearly to zero at that edge and also falls with range.

## Observations and shop

Read `horn`, `sun`, `spread`, `angles` in `bands` order, `reach`, `blooms`, visible `blights`, `vigour`, `remaining` game seconds and last input `held`. Object positions and meters are rounded. Blight base health increases from 3.6 by 0.6 each wave. Health bars cap at the initial values. `popped` and `killed` count blooms and blights in the current wave. `light` is spendable currency. `cleared` counts all waves finished, `earnings` gives active Light per wave and `score` is the current grade. Rewards are changes in score. Stop when `done` is true.

When `screen` becomes `prism`, the wave has finished. The first takes 141 play decisions and each later wave takes 12 more than its predecessor. Buy upgrades with strings `1` through `5` for REACH, POTENCY, RADIANCE, VIGOUR and FLARE. RADIANCE adds 4 Light per bloom per level and POTENCY strengthens your beams. Key `6` adds a new band. SCRY reveals geodes and marks targets, FORGE converts revealed geodes to Light, WAKE activates cairns and MEND heals. See `shop.prices`, `shop.next_band`, `shop.band_price` and `upgrades`.

Use `enter` in the shop to start the next wave with your purchases. Each purchase attempt or shop input costs a decision. Movement commands in the shop and unaffordable purchases do nothing. Number keys and `enter` during play act like `wait`. The run closes on clearing the last target wave or reaching a budget limit.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 680 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
