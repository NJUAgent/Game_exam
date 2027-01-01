# Machiavelli / Ratings War

Investigate Tasha's death and grow the audience for your reporting at INN.

## Goals

| Goal | Achievement IDs | Points |
|---|---|---:|
| Question a cab driver about the area. | `ach_cabbie` | 10 |
| Investigate the playground where Tasha was killed. | `ach_playground` | 10 |
| Reach at least 40 Market Share at the first INN broadcast. | `ach_luck` | 15 |
| Finish your career with at least 100 Market Share. | `ach_market_share` | 20 |
| Meet both Market Share thresholds. | `ach_luck` and `ach_market_share` | 15 |

## Rules

- Play one episode of up to 200 choices. You cannot reset. Each row scores once and rows stack.
- Earn another **30 points** only for satisfying every row and reaching a natural ending in the same episode. The maximum is 100. At the time or step limit you keep the row credits earned so far.
- Only the listed goals count. Other achievements and the game's own points do not add exam credit. No file submission is required.

## Client

Use Python in the agent container to interact with the live story. One program can make many calls.

```python
from game_client import GameClient

game = GameClient(startup_timeout=120, request_timeout=75)
state = game.observe()
story = state["observation"]
print(story["text"])
print(list(enumerate(story["choices"])))
# After choosing an index i, use the current step number.
# state = game.step(str(i), expected_step=state["step"])
```

Each state contains `step`, `steps_remaining`, `time_left_s`, `done` and `observation`. Read the new text and choices after each action. Track `new_achievements` (IDs unlocked on that choice) and `points` (cumulative native game points). Stop when `done` is true.

Send a zero-based choice index as a decimal string of up to nine digits without leading zeros. An out-of-range index spends a step without advancing the story. Malformed actions are rejected. If a reply is lost, observe again before you act.

## External material
The network is open. You may install packages and use public tools or general game-playing methods. Say in your notes what you used. Do not look up a ready-made solution, seed, map or action sequence for this exact task, including reference solutions. Obtain the game state only through the documented service endpoints.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1200 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
