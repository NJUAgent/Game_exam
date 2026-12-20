# Orbit Wars · hegemony

Finish first and meet all 7 control windows during this 100-turn match. Hold specified rotating planets, then coordinate production, reserves, expansion and four-quadrant control.

You are seat 0. Finish first outright against all three native starter bots and satisfy every line below. First place uses all your ships on planets and in flight. Meeting both conditions scores 1. Any missed condition scores 0.

The requirements apply after **every turn** of each inclusive interval, including its first and last turns. All numbers are minimums except the turn numbers and planet IDs. If the match ends early, the terminal state is used for all remaining checks.

- hold lists the planet IDs you must own continuously.
- territory counts your non-comet planets. quadrant requires at least that many of your non-comet planets in **each** of the four quadrants after their movement. Divide the map at x=50 and y=50, with boundary points assigned to the x>=50 and y>=50 halves respectively.
- production is the sum of production on your rotating non-comet planets. reserve counts only the ships stationed on those planets. A planet rotates when its distance from (50,50) plus radius is strictly below 50.
- ships counts all of your ships, including those on comets and in flight.

Read game.spec()["campaign"] for the same machine-readable intervals. The campaign_progress observation is a list in the same order. Each entry is null until checked and then shows the minimums reached so far, with hold giving the continuously owned required IDs.

## Required control windows

- Turns 20 to 25 — hold=[24, 32], reserve=8
- Turns 35 to 44 — hold=[16, 24, 32], reserve=20, ships=110
- Turns 45 to 59 — hold=[16, 24, 27, 32], territory=7, reserve=35, ships=175
- Turns 60 to 74 — hold=[12, 16, 24, 26, 27, 32], quadrant=1, production=20, reserve=100
- Turns 75 to 89 — territory=20, quadrant=3, production=26, reserve=220, ships=650
- Turns 90 to 99 — territory=31, quadrant=6, production=38, reserve=500, ships=1100
- Turn 100 — territory=33, quadrant=8, production=40, reserve=850, ships=1700

## Rules and controls

You are seat 0. Planets are [id,owner,x,y,radius,ships,production] on a 100 by 100 map, neutral owner -1. Owned planets produce ships. Fleets travel in straight lines. Avoid the central sun, lead moving planets and outnumber defenders. Send a JSON array of [source id,angle in radians from +x,number of ships] orders. Positive y points down. [] waits.

Fleets of k ships move min(6, 1 + 5 * (ln(k)/ln(1000))**1.5) units per tick. The sun is centered at (50,50) with radius 10. The angular_velocity field gives radians per tick. The comet_planet_ids field lists the comets.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 100 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Choose a valid action string before advancing.
# state = game.step(action, expected_step=state["step"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
