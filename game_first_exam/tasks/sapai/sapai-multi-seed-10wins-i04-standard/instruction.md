# Super Auto Pets · multi-seed-10wins

Complete all five arenas with new shops and opponents in each. Earn ten wins in at least four of the five arenas. The final arena may be a loss. Meeting the objective earns 100 points. All other outcomes earn 0.

## Rules

- Write a program that controls the game using the Python client. It may make many calls per execution. Inspect the returned JSON in your program. Keep your controller at `/app/output/gen.py` for the record.
- You have one episode with no reset or undo. Complete 5 arenas, with at most 1000 accepted decisions per arena (5000 total). A win on the last allowed decision counts. Reaching the decision limit without winning is a loss.
- The session has one shared time limit. Waiting consumes time without advancing the game. The next arena starts automatically in the same reply. You must finish the entire series even if the result appears decided.

## Client

```python
from game_client import GameClient

game = GameClient()
print(game.spec()["action_schema"])        # static request format
obs = game.observe()                       # query without taking a turn
if not obs["done"]:
    data = obs["observation"]
    print(data["legal_actions"])           # currently available indices
    index = data["legal_actions"][0]         # syntax example only
    obs = game.step(str(index), expected_step=obs["step"])
    print(obs["step"], obs["done"], obs["time_left_s"])
```

## Observations and actions

`data["state"]` gives gold, turn, wins, lives, losses, max_losses (null if uncapped), target_wins and steps_left for this arena. Team slots hold a pet's name, attack, health and status or null. Shop slots give slot_type, name, cost and pet stats. The flat upstream vector is available as `data["native_observation"]`. No opponent lineup is revealed.

`run` is one-based. `runs_total`, `runs_required_success` and `completed_runs` track progress. Each completed arena reports won (0 or 1), wins and lives.

Pick an integer from `legal_actions` and submit it as a decimal string. Use zero-based team positions t, shop pet indices p and food indices f. Count pets and foods separately in shop order.

| Index | Native action |
| --- | --- |
| 0 | End turn and battle |
| 1 + p | Buy a pet |
| 7 + 5f + t | Feed one pet |
| 17 + 5p + t | Buy and merge into t. For this action only, count just shop pets matching a team species |
| 47–56 | Merge two team positions in lexicographic pair order starting with (0,1) |
| 57 + t | Sell |
| 62 | Roll |
| 63 + f | Buy team food |
| 65 and above | Reorder the team. The available block lists permutations lexicographically, skipping the identity |

A decrease in lives counts as one loss regardless of damage. An arena ends at the target, elimination, turn 25, the loss ceiling being exceeded, or its action limit. Native reward after each legal action is the win count divided by ten. The objective above determines points.

## Feedback

`step()` returns the same fields as `observe()`. Read progress from the snapshot. There is no reward field in the live response. The top-level `step` counts accepted decisions across the episode. `steps_remaining` is null because limits apply within each game. Illegal indices are rejected without spending a decision. If a response is lost, call `observe()` to check progress before acting. Stop when `done` is true.

## External material
Work offline using the supplied game interface and installed tools. Do not use external services, hidden state, recorded solutions or pretrained policies.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 3000 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
