# Screeps · A4

Upgrade the controller in W0N1 from level 1 to level 2 (200 progress). A must deliver at least 50 energy to the spawn and B at least 100. A must contribute at least 120 upgrade points and B at least 70. Meet the tick 299 checkpoint and finish the road at (24, 20) by adding the remaining 100 construction points.

## Rules

- Drive the game with a Python program. One run of your program can issue many steps. Print the observations you need to inspect.
- One episode, no reset, at most 407 ticks. Stop when `done` is true. Level 2 ends the episode immediately, even with unmet goals. At either limit the current state counts.
- Score out of 100 = `0.75 * (25 U + 75 min(U, D, P, Q, R)) + 25 * success`. Cap ratios at 1. U is controller progress / 200, or 1 at level 2. D is the smaller of the two delivered amounts divided by their respective quotas. P and Q are A and B upgrade contributions divided by their respective quotas. R is `built / 100`. Success is 1 only at level 2 with every goal met, including the tick 299 checkpoint. Otherwise it is 0.
- The service scores the live state. No file submission is required.

## Checkpoint

By the end of tick 299 both deliveries must be complete, the road must have 100 new points and upgrades must be at least 70 for A and 20 for B. The observation's separate `checkpoint` is `None` before tick 299. At that tick it permanently records actual `ticks`, `delivered`, `upgraded` and `built`. Later work cannot repair a missed checkpoint. Ending before tick 299 also misses it.

## Client

```python
from game_client import GameClient  # /app/game_client.py

game = GameClient(startup_timeout=120, request_timeout=75)
print(game.spec()["action_schema"])
obs = game.observe()  # spends no tick
print(obs["step"], obs["steps_remaining"], obs["observation"])
# if not obs["done"]:
#     obs = game.step("wait wait wait", expected_step=obs["step"])  # one tick
```

## Orders and observations

Send one space-separated string per tick in the order spawn, A, B. Each field may be `wait`. A legal order that fails still spends the tick. The client supplies the request ID. Retry a lost response only with the same ID, step and payload.

- The spawn at (25, 25) starts with 300 energy. It regenerates one per tick up to 300, leaving less room for deliveries. `spawn-A` and `spawn-B` each cost 200 and take 9 ticks. A worker ignores orders while spawning and carries up to 50.
- Read `creeps` as [name, x, y, energy] rows. Each worker has one WORK, one CARRY and one MOVE. Movement orders request a native pathfinding step. Repeat them as needed. Fatigue, cargo and collisions can delay movement. Range is the larger absolute coordinate difference. Read `walls` and `swamps` as inclusive rectangles [left, top, right, bottom]. Walls block movement and swamps increase fatigue.
- Use `to-source` for A's mine at (11, 13) or B's at (33, 27), then `harvest` within range 1 for up to 2 energy. `sources` and `source_energy` list coordinates and remaining amounts.
- Use `to-spawn` and `deposit` within range 1 to transfer as much cargo as fits. Only actual transfers count. `spawn_energy` includes passive regeneration.
- Use `to-controller` and `upgrade` within range 3 of (15, 19) to spend 1 energy for 1 point. If both upgrade for the last point, A gets credit. `controller_level`, `controller_progress` and `ticks` track progress. `delivered` and `upgraded` hold cumulative amounts in A, B order.
- A and B can also use `to-shared` and `harvest-shared` for the same third mine at (22, 18). A, B and the shared mine start with 100, 150 and 100 energy respectively. These mines refill to 3000 on the native 300-tick regeneration cycle. Read `source_energy` in the same order as `sources`.
- Use `to-site` to approach the road and `build` within range 3 to turn up to 5 carried energy into as many construction points. `site` is the location. `built` counts new work by both workers, starting at 0. The site closes when it reaches `required` (100).

## External material
The network is open. You may install packages and use public tools or general game-playing methods. Say in your notes what you used. Do not look up a ready-made solution, seed, map or action sequence for this exact task, including reference solutions. Obtain the game state only through the documented service endpoints.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 900 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
