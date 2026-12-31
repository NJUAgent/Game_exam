# LOLPlay

Control Caitlyn and reach at least 30 creep score (CS) within 600 seconds after setup. The scorer samples when you stop, finish your session, exhaust the action cap or reach the deadline. Reaching the target scores 1, otherwise 0.

## Rules

Play one live Summoner's Rift custom game through the Python client. No reset or file submission.
The first observe call prepares the match and may take up to 600 seconds.
You have at most 100 accepted inputs, including markers. The game runs continuously.

## Client

```python
from external_client import GameClient
game = GameClient()
print(game.spec())                    # available keys and actions
obs = game.observe()                  # request a fresh primary-screen PNG
if not obs['done']:
    game.save_image(obs, '/app/output/view.png')
    reply = game.step({'action_type': 'PRESS', 'key': 'space'}, obs['step'])
    print(reply['step'], reply['done'], reply['time_left_s'])
```

Inspect saved images through your tools. Absolute integer pixels start at the top left.
Use MOVE_TO, CLICK, DOUBLE_CLICK or RIGHT_CLICK with x and y. CLICK accepts button
(left, middle, right) and num_clicks (1 to 3). PRESS takes one listed lowercase key.
MOVE_TO and PRESS allow duration from 0 to 1 second. HOTKEY takes keys such as
["ctrl","q"] for Q/W/E/R only. Use the string "WAIT" for no input, or "DONE" or
"FAIL" to stop inputs. Stopping never declares a win.

Each step sends one action with the current step index and returns status without a frame.
Use game.status() after a lost reply before deciding whether to retry. Invalid or stale
actions are rejected. Stop when done is true. No live statistics or intermediate rewards are returned.

## External material
Public package installation is allowed. Do not look up solutions for this task.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1320 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The session budget includes setup, tools and waiting. The first observation prepares the native game. Its 600-second clock starts when setup finishes. The time_left_s field reports the remaining native time.
