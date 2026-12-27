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

- Submit two names from the settled inventory or the upcoming unlocks separated by one `+` (at most 256 characters). Order is irrelevant. You may use a name twice. Ingredients stay in the inventory.
- Each accepted pair spends a step, including a failed combination, an unavailable ingredient or an old result. Malformed commands are rejected without spending a step. A pair may yield several products across repeated attempts, one new direct result at a time.
- `last` is initially null. `last.match` indicates a matching recipe, even if its result is already owned. `last.added` lists items actually added during this step.
- When your inventory reaches 50 or 100, the next accepted pair first unlocks metal or time if missing. You can use that item in the pair. The last feedback field `last.next_unlocks` lists these upcoming ingredients. Reading the inventory, stopping or exhausting your action budget gives no extra unlock.
- Read `step`, `steps_remaining`, `time_left_s` and `done` from the returned snapshot. After a lost reply call `observe()` to check progress before choosing another action.

## External material
The network is open. You may install packages and use general tools. Do not look up or import recipes, combination tables, walkthroughs, precomputed solutions or hints for this game. Only use the documented client to obtain game state.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
