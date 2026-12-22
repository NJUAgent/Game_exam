# SAPAI Gym · SAPAI-MultiSeed10Wins

You play Super Auto Pets on the native sapai-gym environment. This exam runs five independent SAPAI arena runs in one episode, each with its own hidden shop/opponent seed and a 1000-action budget; the seeds are not shown in the observation.

**Task.** Play five consecutive arena runs from fresh shops with frozen hidden seeds; in at least four of the five runs, reach ten wins before losing all lives or exhausting the run budget.

## Rules
- **Drive the shop and battles with a program.** Use the Python client to read the state observation and submit one legal action index per action. Your program may run many actions in one execution.
- **No reset or undo.** You get one episode. Stop submitting actions when `done` is true.
- **One action = one native action.** Each accepted action is one legal SAPAI action index. The action budget is 1000 actions per run; the episode's total budget is 5000 accepted actions.
- **Multi-run exam.** This episode runs 5 consecutive arena runs from fresh shops with hidden frozen seeds; every run has a 1000-action budget. At least 4 runs must reach the 10-win target. The observation shows the run number and completed-run results (not the seeds). `done` becomes true only after the last run.
- The service records your live episode and grades it. Leave your main control script at `/app/output/gen.py` for the record.
- **Nothing is put into your context automatically.** Observations come back as a JSON dictionary in Python. What you print, inspect and store is your code's decision.

## Scoring
Finish all five runs. A run counts as a win if you reach 10 battle wins within its action budget before losing all lives. You earn **100 points** for at least four successful runs and **0 points** otherwise. One failed or timed-out run is allowed.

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
    print(data["state"]["team"], data["state"]["losses"], data["state"]["max_losses"])
    print(data["run"], data["runs_total"], data["runs_required_success"])

# Replace "0" with a legal action index chosen from the observation.
# if not obs["done"]:
#     obs = game.step("0", expected_step=obs["step"])  # one native action
#     print(obs["step"], obs["done"])
```

### Observations
`observation` holds `state`, `legal_actions`, `run` (1-based current run), `runs_total`, `runs_required_success` and `completed_runs` (finished-run summaries `won`, `wins`, `lives`). `state` is the live player snapshot as JSON: `gold`, `wins`, `lives`, `turn`, `losses` (battle losses in this run), `max_losses` (the exam loss limit or null), `team` (5 pet slots with `name`, `attack`, `health`, `status` or null), `shop` (slots with `slot_type`, `name`, `cost`), `target_wins` and `steps_left` (remaining actions in this run). `legal_actions` is the list of native action indices accepted at this step.

### Actions and feedback
Each `step()` applies one legal action index and returns the next snapshot with the same fields as `observe()` (`observation`, `step`, `done`, `steps_remaining`, `time_left_s`). `step` counts accepted actions across all runs; the native budget ends the episode at 5000. `done` becomes true when the last run reaches its win/loss target or its run budget is exhausted. `steps_remaining` is `None` because the service adds no cap beyond the native limit.

Actions are legal action index as a decimal string (for example `"0"`, `"1"`, `"2"`), chosen from `legal_actions`. Pass the current `step` as `expected_step`. An unknown action, an illegal index or a stale step raises `ValueError` without executing anything; call `observe()` before choosing your next move if a response was lost. A single `observe()` costs nothing; every accepted action advances the environment.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 3000 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
