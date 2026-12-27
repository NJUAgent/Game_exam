# FootsiesGym · Footsies-FiveStrongGames

You control seat p1 in a Footsies duel on the native footsies-gym C backend. This exam runs five consecutive duels, one 4000-step game each, against the same frozen strong opponent policy (the upstream Footsies BattleAI rule policy).

**Task.** Win at least four of five consecutive duels: finish all five games and earn a higher native reward than p2 in at least four.

## Rules
- **Drive the game with a program.** Use the Python client to read the structured state observation and submit one of the 6 discrete actions per step. Your program may run many steps in one execution.
- **No reset or undo.** You get one episode. Stop submitting actions when `done` is true.
- **One action = one native step.** Each accepted action advances the current native duel one step (frame skip 4, action delay 8 frames). Each duel has a native step budget of 4000 steps; the episode's total budget is 20000 accepted steps across 5 duel(s). A timeout counts as no win. A native KO on the final allowed step takes precedence.
- The service records your live episode and grades it. Leave your main control script at `/app/output/gen.py` for the record.
- **Nothing is put into your context automatically.** Observations come back as a JSON dictionary in Python. What you print, inspect and store is your code's decision.
- **Multi-game exam.** This exam runs five consecutive duels (one 4000-step game each) against the same frozen strong opponent; at least four wins are required. The observation shows the current phase number, finished-game results and the wins required. When one duel finishes, the next one starts in the same episode; `done` becomes true only after the last duel.

## Scoring
Finish all five duels. A duel counts as a win when it ends natively within 4000 steps and p1 has a higher cumulative reward than p2. A draw, loss or timeout contributes no win. You earn **100 points** for at least four wins and **0 points** otherwise.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
spec = game.spec()                            # interface settings
print(spec["action_schema"]["enum"])          # the 6 discrete action names
print(spec["reset_budget"])                   # 0: no resets

obs = game.observe()                          # current snapshot without spending a step
print(obs["step"], obs["done"])               # accepted steps so far and whether the episode ended
if not obs["done"]:
    data = obs["observation"]                 # structured fight state as JSON
    print(data["legal_actions"])              # the 6 action names
    print(data["opponent"])                   # opponent policy label ("hidden" when not disclosed)
    print(data["phase"], data["phases_total"])  # current game number and total games
    print(data["state"]["p1_position_x"], data["state"]["p2_position_x"])

# Replace "forward" with an action chosen from the observation.
# if not obs["done"]:
#     obs = game.step("forward", expected_step=obs["step"])  # one native step
#     print(obs["step"], obs["done"])
```

### Observations
The 88 values in `features` are the native p1 observation. Among private features, only your own charge and dash readiness are visible. Directions are relative to your facing. A command takes effect after two steps (eight native frames). The wall clock is shared across the whole episode.

`observation` holds `state`, `legal_actions`, `agent` (`p1`), `opponent` (the frozen opponent label, or `hidden` when the exam withholds it), `phase` (1-based current game number), `phases_total`, `phase_wins` (1/0 for each finished game) and `wins_required`. `state` is the native per-agent info dictionary of both fighters as JSON: `p1_position_x`, `p2_position_x`, `p1_velocity_x`, `p2_velocity_x`, `p1_vital_health`, `p2_vital_health`, `p1_guard_health`, `p2_guard_health`, `p1_current_action_id`, `p2_current_action_id` and related action-frame, hit-stun and facing fields, plus `round_states`, `frame_counts`, `dones`, `rewards` and `t` (the step counter).

### Actions and feedback
A native win gives p1 +1, a loss gives −1 and a duel timeout gives 0. An unfinished episode earns 0 points. The opponent receives the opposite reward. Each `step()` applies one of the 6 discrete actions and returns the next snapshot with the same fields as `observe()` (`observation`, `step`, `done`, `steps_remaining`, `time_left_s`). `step` counts accepted steps across the episode. The total is at most 20000. A KO can end a duel earlier. `done` becomes true when the last game ends or its budget is exhausted. `steps_remaining` is `None` because the service adds no cap beyond the native limit.

The 6 actions: `none`, `back`, `forward`, `attack`, `back_attack`, `forward_attack`. Pass the current `step` as `expected_step`. An unknown action or stale step raises `ValueError` without executing anything; call `observe()` before choosing your next move if a response was lost. An `observe()` call uses no game steps; every accepted action advances the current duel.

## External material
You may install packages, read installed code, and use public tools and pretrained controllers. Note any external resources used. Do not look up or download a ready-made solution to this exact task, including reference solutions. Network access is open.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 3000 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
