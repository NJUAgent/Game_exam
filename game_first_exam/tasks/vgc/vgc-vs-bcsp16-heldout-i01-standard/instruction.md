# VGC · gen9championsvgc2026regma

You control two active Pokémon at a time. Teams are drawn from the held-out pool.

**Task.** Win at least three of five VGC doubles battles against the 16-team self-play initialized from behavior cloning policy (`bcsp16`). Use the Python client to choose a legal action for each active slot.

## Rules
- **Drive the battle with a program.** Use the Python client to read observations and submit actions. Your program may run many turns in a loop.
- **No reset or undo.** You get one episode. Stop submitting actions when `done` is true.
- **Two actions advance one turn.** Submit one action for slot 0, then one for slot 1; the adapter applies both together and returns the result.
- The service records your live episode and grades it. Leave your main control script at `/app/output/gen.py` for the record.
- **Nothing is put into your context automatically.** Observations come back as JSON in a Python dictionary. What you print, inspect and store is your code's decision.

## Scoring
Each win earns **20 points** out of 100. The primary score is wins divided by five. At least three wins count as success. Unfinished battles contribute zero wins. The next battle starts automatically under the same time limit. Keep playing until `done` is true.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
spec = game.spec()                         # interface settings and action grammar
print(spec["action_schema"])               # the accepted action format for this task
print(spec["opponent"])                    # the fixed native opponent

obs = game.observe()                       # current snapshot without spending a turn
print(obs["step"], obs["done"])            # accepted submissions so far and whether the episode ended
if not obs["done"]:
    data = obs["observation"]["observation"]              # battle state serialized as JSON
    print(data)                            # inspect the fields you need

# Submit one action index per active slot. Read `data["slot"]` and
# `data["available_actions"]` (a list of "<index>: <order>" entries) to pick.
# if not obs["done"]:
#     obs = game.step("7", expected_step=obs["step"])   # slot 0: move index 7
#     obs = game.step("12", expected_step=obs["step"])  # slot 1: move index 12 (one turn done)
```

### Observations
`obs["observation"]["observation"]` is the native battle state serialized as JSON with these fields:

- `active` / `opponent_active`: the Pokémon currently on the field (species, HP fraction, status, ability, item, available moves).
- `team` / `opponent_team`: lists of Pokémon currently visible for each side.
- `weather`: the current weather, if any.
- `slot`: which active slot the next action is for (0 or 1).
- `available_actions`: the legal actions for that slot, each `"<index>: <order>"` (moves, switches, terastallize).

Team preview is automatic. The inner step counter counts native turns. Use the outer `obs["step"]` for `expected_step`.

Field names match the adapter's serialization (`game_first_exam/benchmarks/vgc/adapter.py`); the agent receives only these player-visible fields, never hidden engine state.

### Actions and feedback
Submit a single action index (a number) chosen from `available_actions`. Submitting for slot 0
returns an updated snapshot asking for slot 1 without advancing the game; submitting for slot 1
applies both actions, advances one turn and returns the next snapshot. The action grammar is declared
in `spec["action_schema"]["pattern"]`. The outer `step` counts accepted submissions. Pass the current `step` as
`expected_step`; if the step number is stale or a response is lost, call `observe()` before
choosing the next action.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
