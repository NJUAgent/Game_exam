# Little Alchemy 2 · Moon Mission

Start with water, fire, earth and air. Collect the following targets in any order during the same episode.

## Rules

| Target | Points |
|---|---:|
| `moon` | 10 |
| `rocket` | 15 |
| `space station` | 20 |
| `astronaut` | 20 |
| `moon rover` | 35 |

Each target scores once. Other discoveries give no points. Reaching all targets ends the episode with 100 points. There is no speed bonus.

Use the live Python client. You have one episode, at most 100 combinations and no resets. You can issue multiple calls in a program. Stop on `done`. Ending your session early or running out of time keeps the credit already earned. No file submission is required.

## Client

```python
from game_client import GameClient

game = GameClient(startup_timeout=120, request_timeout=75)
print(game.spec())                      # targets and action limits
obs = game.observe()                    # no action spent
print(obs["observation"])               # inventory, attempts and last
# After choosing two inventory names a and b:
# if not obs["done"]:
#     obs = game.step(f"{a}+{b}", expected_step=obs["step"])
#     print(obs["observation"]["last"])
```

## Actions and feedback

- Submit two names from `inventory` separated by one `+` (at most 256 characters). Order is irrelevant. You may use a name twice. Ingredients stay in the inventory.
- Each accepted pair spends a step, including a failed combination, an unavailable ingredient or an old result. Malformed commands are rejected without spending a step. A pair may yield several products across repeated attempts, one new direct result at a time.
- `last` is initially null. `last.match` indicates a matching recipe, even if its result is already owned. `last.added` lists all new items, including automatic unlocks when inventory reaches 50 or 100, even on the final action.
- Read `step`, `steps_remaining`, `time_left_s` and `done` from the returned snapshot. After a lost reply call `observe()` to check progress before choosing another action.

## External material
The network is open. You may install packages and use general tools. Do not look up or import recipes, combination tables, walkthroughs, precomputed solutions or hints for this game. Only use the documented client to obtain game state.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
