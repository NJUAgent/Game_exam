# SAPAI Gym · SAPAI-TeamBuilding

You play Super Auto Pets on the native sapai-gym environment. You play Super Auto Pets (sapai-gym environment); the player starts with the default team and shop, and the opponent lineup is frozen by a seeded generator.

**Task.** Build a legal five-pet team and win one battle against the frozen seeded opponent lineup. The episode ends when the native environment ends or the first win is achieved.

## Rules
- **Drive the shop and battles with a program.** Use the Python client to read the state observation and submit one legal action index per action. Your program may run many actions in one execution.
- **No reset or undo.** You get one episode. Stop submitting actions when `done` is true.
- **One action = one native action.** Each accepted action is one legal SAPAI action index. The native action budget is 100 actions; the frozen target is 1 win(s). The episode ends natively, when the target wins are reached (success) or when the budget is exhausted (failure).
- The service records your live episode and grades it. Leave your main control script at `/app/output/gen.py` for the record.
- **Nothing is put into your context automatically.** Observations come back as a JSON dictionary in Python. What you print, inspect and store is your code's decision.

## Scoring
You earn **100 points** if you reach at least 1 win before the step budget is exhausted (the frozen win target). Any other outcome, including an action-budget timeout, earns **0 points**.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
spec = game.spec()                            # interface settings
print(spec["action_schema"])                  # the action format (a legal action index as text)
print(spec["reset_budget"])                   # 0: no resets

obs = game.observe()                          # current snapshot without spending an action
print(obs["step"], obs["done"])               # accepted actions so far and whether the episode ended
if not obs["done"]:
    data = obs["observation"]                 # player/team/shop state as JSON
    print(data["legal_actions"])              # legal action indices this step
    print(data["state"]["team"])              # your current team

# Replace "0" with a legal action index chosen from the observation.
# if not obs["done"]:
#     obs = game.step("0", expected_step=obs["step"])  # one native action
#     print(obs["step"], obs["done"])
```

### Observations
`observation` holds `state` and `legal_actions`. `state` is the live player snapshot as JSON: `gold`, `wins`, `lives`, `turn`, `team` (5 pet slots with `name`, `attack`, `health`, `status` or null), `shop` (slots with `slot_type`, `name`, `cost`), `target_wins` and `steps_left`. `legal_actions` is the list of native action indices accepted at this step.

### Actions and feedback
Each `step()` applies one legal action index and returns the next snapshot with the same fields as `observe()` (`observation`, `step`, `done`, `steps_remaining`, `time_left_s`). `step` counts accepted actions; the native budget ends the episode at 100. `done` becomes true when the native environment ends, the target wins are reached or the budget is exhausted. `steps_remaining` is `None` because the service adds no cap beyond the native limit.

Actions are a legal action index as a decimal string (for example `"0"`, `"5"`, `"12"`), chosen from `legal_actions`. Pass the current `step` as `expected_step`. An unknown action, an illegal index or a stale step raises `ValueError` without executing anything; call `observe()` before choosing your next move if a response was lost. A single `observe()` costs nothing; every accepted action advances the game.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
