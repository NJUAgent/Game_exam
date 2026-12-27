# VGC · gen9championsvgc2026regma

You control two active Pokémon at a time. Teams are drawn from the held-out pool.

**Task.** Win at least three of five VGC doubles battles against the 16-team self-play initialized from behavior cloning policy (`bcsp16`). Use the Python client to choose a legal action for each active slot.

## Rules
- **Drive the battle with a program.** Use the Python client to read observations and submit actions. Your program may run many turns in a loop.
- **No reset or undo.** You get one episode. Stop submitting actions when `done` is true.
- **Two submissions per decision.** Choose slot 0 first. Read the new legal list before choosing slot 1. The same teammate cannot switch into both positions. A forced replacement may leave the turn number unchanged. If only the opponent acts, submit the listed pass for each slot.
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

    # One legal submission. Read the returned list again before the next one.
    choice = data["available_actions"][0].split(":")[0]
    obs = game.step(choice, expected_step=obs["step"])
```

### Observations
`obs["observation"]["observation"]` is the native battle state serialized as JSON with these fields:

- `active` / `opponent_active`: the Pokémon currently on the field (species, HP fraction, status, ability, item, available moves).
- `team` / `opponent_team`: lists of Pokémon currently visible for each side.
- `weather`: the current weather, if any.
- `slot`: which active slot the next action is for (0 or 1).
- `available_actions`: the legal actions for that slot, each `"<index>: <order>"` (moves, switches, terastallize).

Team preview is automatic. Showdown determines the result. The native environment supplies no incremental reward, so the reported return is zero. The inner step counter counts joint decisions. Use `turn` for the Showdown turn, `pending` for the slot 0 selection and `game`, `games_played` and `wins` for series progress. Use the outer `obs["step"]` for `expected_step`.

Field names match the adapter's serialization (`game_first_exam/benchmarks/vgc/adapter.py`); the agent receives only these player-visible fields, never hidden engine state.

### Actions and feedback
Submit a single action index (a number) chosen from `available_actions`. Submitting for slot 0
returns an updated snapshot asking for slot 1 without advancing the game; submitting for slot 1
applies the joint decision and returns the next snapshot. An incompatible choice raises ValueError without consuming a step or clearing slot 0. The action grammar is declared
in `spec["action_schema"]["pattern"]`. The outer `step` counts accepted submissions. Pass the current `step` as
`expected_step`; if the step number is stale or a response is lost, call `observe()` before
choosing the next action.

## External material
You may install packages, read installed code, and use public tools and pretrained controllers. Note any external resources used. Do not look up or download a ready-made solution to this exact task, including reference solutions. Network access is open.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
