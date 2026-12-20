# Selenia City / test3.json

Connect astronauts to matching lunar modules over 20 months. Each landing pad receives the same group every month after opening. A delivery earns 50 minus the number of travel days, plus 50 minus the number of earlier arrivals at that module this month (minimum bonus 0). Undelivered passengers leave at month end. Exam credit scales linearly up to full credit at 244440 native points.

Read `input_lines` in order. The first line gives resources. Each of three blocks starts with a count followed by that many rows. Routes list two endpoints and capacity (0 for a one-way teleporter). Pods list ID, stop count and stops. New buildings list type, ID, x and y. Landing pads (type 0) also list passenger count and desired types. Remember previously revealed buildings.

Submit one line per month, up to 4096 characters. Separate commands with semicolons.

- `TUBE a b` costs the distance multiplied by 10, rounded down. Tubes cannot cross or pass through other buildings. Each building accepts at most five tubes. A tube starts with capacity one pod per day. `UPGRADE a b` costs the original price times the new capacity.
- `TELEPORT a b` costs 5000 for a one-way link. A building can belong to only one teleporter. Tubes and teleporters are permanent.
- `POD id stop1 stop2 ...` costs 1000. Use IDs 1–500. A pod carries ten passengers and follows connected tubes, one per day. Repeat the first stop at the end to loop. `DESTROY id` removes a pod and returns 750.
- `WAIT` makes no changes. Unused resources earn 10% interest, rounded down.

Each month lasts 20 days. Passengers minimize the number of remaining tube rides, taking instantaneous teleporters that do not increase it and boarding pods only if the next stop reduces it. Lower pod IDs have priority. Pods return to their starting stops each month. A step rewards the increase in native points.

One episode, at most 20 actions, no resets. Stop when `done` is true.

Use the live service through `/app/game_client.py`:

```python
from game_client import GameClient
game = GameClient(startup_timeout=120, request_timeout=75)
print(game.spec())
obs = game.observe()
print(obs["observation"])
# obs = game.step(action, expected_step=obs["step"])
```

The public envelope contains step, done, steps_remaining and time_left_s. Each action requires the current expected_step and a request_id; the client creates an ID if omitted. Retry a lost response only with the same ID and identical payload. The service deduplicates it without advancing the environment again. Only spec, observe, status and submit are available. Agent-written output files do not determine scores.

## External material
The network is open. You may install packages and use public tools or general game-playing methods. Say in your notes what you used. Do not look up a ready-made solution, seed, map or action sequence for this exact task, including reference solutions. Obtain the game state only through the documented service endpoints.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 900 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
