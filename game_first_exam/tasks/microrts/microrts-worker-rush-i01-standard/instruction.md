# Win the MicroRTS match

Defeat the opposing team on a 16 by 16 map. Destroy all enemy units and buildings before the native match limit. You control player 0.

## Rules

Play one episode with no reset. The engine advances one cycle per accepted action, up to 2000 cycles. Your program can call `observe()` whenever it needs the current state. Winning passes. A draw, a loss or failing to win within the time limit does not pass. No file submission is required.

## Client

```python
import json
from game_client import GameClient

game = GameClient()
spec = game.spec()
obs = game.observe()
print(obs["observation"])
# Example syntax for advancing one cycle with no new commands:
# obs = game.step(json.dumps([]), expected_step=obs["step"])
```

A step returns the next observation, step number and `done`. Stop sending commands once `done` is true.

## Observations

`board[y][x]` is the native one-hot grid. Its channel groups have sizes 5, 5, 3, 8 and 6. They encode hit points, carried resources, owner, unit type and current action. Owner index 0 indicates a neutral cell or empty cell, and 1 and 2 identify players 0 and 1. Unit type index 0 is empty. Other unit type indices are one plus the native ID in `spec["unit_types"]`.

`action_mask` maps source cell numbers to the legal-parts bit vector. Cell numbers are `y * 16 + x`, with x increasing right and y increasing down. The mask groups have the sizes listed in `spec["action_sizes"]`, in command argument order.

## Actions

Send a JSON string containing a list of zero or more commands. Each command has eight integers.

| Index | Meaning |
| --- | --- |
| 0 | Source cell number |
| 1 | Action type. 0 wait, 1 move, 2 harvest, 3 return resources, 4 produce, 5 attack |
| 2–5 | Direction for move, harvest, return and produce respectively. 0 up, 1 right, 2 down, 3 left |
| 6 | Unit type ID for production |
| 7 | Attack target, encoded as `(dy + 3) * 7 + (dx + 3)` relative to the source cell |

Unused parameters can be zero. Send only one legal command per idle source cell. An unavailable or duplicate command is ignored; any ongoing native actions continue.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
