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
The network is open. You may install packages and use public tools or general game-playing methods. Say in your notes what you used. Do not look up a ready-made solution, seed, map or action sequence for this exact task, including reference solutions. Obtain the game state only through the documented service endpoints.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
