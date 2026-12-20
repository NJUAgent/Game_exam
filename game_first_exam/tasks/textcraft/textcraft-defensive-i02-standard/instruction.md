# TextCraft · Bottleneck vs Defensive

Win as player 1 on Bottleneck against the native Defensive bot. Destroy the other side's command center while keeping yours.

## Rules

Write and run code through the public client. The match waits between calls. Each step advances both players by one tick. You cannot reset. A win scores 1. Losing, surrendering, drawing at tick 500 or leaving the match unfinished scores 0. Only the match counts.

## Client

```python
import json
from game_client import GameClient

game = GameClient()
print(game.spec()["rules"])  # unit costs, map legend and order formats
state = game.observe()
print(state["observation"]["text"])
# Example only. An empty array lets existing orders continue for one tick.
if not state["done"]:
    state = game.step(json.dumps([]), expected_step=state["step"])
```

## Observations

Read `observation.text` for resources, unit and building IDs, visible enemies, memory, alerts and the minimap. Coordinates are zero-based [x, y] from the top left. Unknown tiles are marked ?. Your program can inspect the returned text after each call.

## Actions and feedback

Send a JSON array as a string. For example, replace the placeholder with a current unit ID in `[{"action":"move","unit_ids":["ID"],"target":[6,7]}]`. The entire request including JSON escaping must fit 4096 bytes. Invalid envelopes are rejected without advancing. A malformed array accepted by the envelope consumes a tick with no new orders and sets `observation.malformed_orders`. The engine reports invalid orders in alerts.

Use the latest `step`. After a lost response, call `observe()` before sending anything else. Stop on `done`. The native `observation.winner` is 1 or 2 for a victory and null while playing or on a draw. Check `steps_remaining` and `time_left_s` for the remaining budget.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
