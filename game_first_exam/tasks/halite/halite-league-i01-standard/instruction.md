# Halite · three opponent tiers

Write one Python controller in `/app/output/` and play all 12 matches. Each tier plays the same two duels and two four-player matches. All opponents in a match use the same tier. On each board you face tiers 3, 4 and 5 in order, from local hazard avoidance to coordinated fleets with danger avoidance and timed returns. The boards alternate between two and four players. Every seat starts with 5,000. Each match lasts up to 120 turns. Elimination or a native match end advances the series immediately.

A strict win by native reward earns 20 points. Regardless of rank, add 80 times the fraction of the net deposit target reached, clipped to [0, 1]. Subtract the opening 5,000 from both your closing bank and the target bank (18,000 in duels, 11,000 with four players). Cargo at sea earns nothing. Ties earn no win bonus. Average four scores per tier, counting unfinished and unplayed matches as zero. The final score is the mean of the three tier scores divided by 100.

## Rules and controls

- Seat 0 on a wrapping 21 by 21 grid. Cells use `row * 21 + column`. The `halite` array holds resources per cell.
- `players[i]` contains `[bank, shipyards, ships]`. Yards map IDs to cells and ships map IDs to `[cell, cargo]`.
- Send a JSON object mapping ship IDs to NORTH, SOUTH, EAST, WEST or CONVERT, and yard IDs to SPAWN. Conversion and spawning cost 500 each. A stationary ship mines. Return to a yard to deposit cargo. On collision the lightest ship survives unless tied. `{}` leaves all units idle.
- `match` is one-based and `tier` is the current opponent level (3 to 5). Clear match-local memory when it changes. The observation's `step` resets to zero and `target` gives the full-credit bank for that map. `last_result` holds the latest completed match or null.

## Client

Use the public Python client for up to 1,440 decisions. The game waits between calls. Each accepted action advances one turn. There is no reset. Use the outer step for every call and stop on the outer `done`.

```python
import json
from game_client import GameClient

game = GameClient()
state = game.observe()
while not state["done"]:
    obs = state["observation"]
    orders = choose_orders(obs)  # implement your controller
    state = game.step(json.dumps(orders), expected_step=state["step"])
```

Check `steps_remaining` and `time_left_s`. Requests including JSON escaping must fit 4,096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
