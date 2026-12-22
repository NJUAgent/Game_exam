# YGOEnv · YGOEnv-RLThreeDecks

You play a Yu-Gi-Oh! duel on the native ygopro engine through the ygoenv environment. This exam runs three consecutive duels against the same frozen pretrained RL opponent (upstream ygoai RNNAgent, release v0.1 0546_22750M.flax_model); the three deck names and duel seeds are hidden at runtime and are not disclosed in the observation. Your single program must handle whatever deck it is given.

**Task.** Play three consecutive duels (one 2000-decision game each) against the frozen pretrained RL opponent; each duel gives you a different hidden deck with a different mechanism, and you must win at least one duel with every deck.

## Rules
- **Drive the duel with a program.** Use the Python client to read the state observation and submit one legal option index per decision. Your program may run many decisions in one execution.
- **No reset or undo.** You get one episode. Stop submitting actions when `done` is true.
- **One action = one native decision.** Each accepted action is one legal option index for your seat; the opponent seat plays inside the native environment. Each duel has a native decision budget of 2000 decisions; the episode's total budget is 6000 accepted decisions.
- **Multi-duel exam.** This episode runs 3 consecutive duels, one 2000-decision game each, in the same episode; at least 3 duels must be won with each of the different decks (all three duels). The observation shows the duel number, the duels required and the finished-duel wins (not the hidden seeds or hidden deck names). `done` becomes true only after the last duel.
- The service records your live episode and grades it. Leave your main control script at `/app/output/gen.py` for the record.
- **Nothing is put into your context automatically.** Observations come back as a JSON dictionary in Python. What you print, inspect and store is your code's decision.

## Scoring
You earn **100 points** if you win at least one duel with each of the three decks (all three duels must be won). A loss, a decision-budget timeout or any other outcome earns **0 points**.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
spec = game.spec()                            # interface settings
print(spec["action_schema"])                  # the action format (a legal option index as text)
print(spec["reset_budget"])                   # 0: no resets

obs = game.observe()                          # current snapshot without spending a decision
print(obs["step"], obs["done"])               # accepted decisions so far and whether the episode ended
if not obs["done"]:
    data = obs["observation"]                 # native observation dictionary (JSON lists)
    print(data["legal_actions"])              # legal option indices for this decision
    print(data["to_play"])                    # 0 (this is your seat)
    print(data["duel"], data["duels_total"], data["duels_required"])

# Replace "0" with a legal option index chosen from the observation.
# if not obs["done"]:
#     obs = game.step("0", expected_step=obs["step"])  # one native decision
#     print(obs["step"], obs["done"], obs["observation"].get("legal_actions"))
```

### Observations
`observation` holds `observation` (the native ygoenv observation dictionary, its arrays serialized as JSON lists: `cards_` shape [160, 41], `global_` [23], `actions_` [24, 12], `h_actions_` [32, 14], `mask_` [160, 14]), `legal_actions` (the option indices accepted at this decision), `to_play` (0 is you), `agent_seat` (0), `steps_left` (remaining decisions in this duel), `duel` (1-based current duel), `duels_total`, `duels_required`, `duel_wins` (1/0 for each finished duel) and `completed_duels`.

### Actions and feedback
Each `step()` applies one legal option index for your seat and returns the next snapshot with the same fields as `observe()` (`observation`, `step`, `done`, `steps_remaining`, `time_left_s`). `step` counts accepted decisions across all duels; the native budget ends the episode after 6000 accepted decisions. `done` becomes true when the last duel ends or its budget is exhausted. `steps_remaining` is `None` because the service adds no cap beyond the native limit.

Actions are the legal option index as a decimal string (for example `"0"`, `"1"`, `"2"`), chosen from `legal_actions`. Pass the current `step` as `expected_step`. An unknown action, an illegal index or a stale step raises `ValueError` without executing anything; call `observe()` before choosing your next move if a response was lost. A single `observe()` costs nothing; every accepted action advances the duel.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
