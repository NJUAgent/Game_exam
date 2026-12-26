# POGEMA · 4-role navigation

Guide four roles to their own goals on an 8×8 grid with one Python policy.

## Rules
- Save `/app/output/policy.py` (1–8,192 UTF-8 bytes). Define `Policy()` with `act(self, obs)`. Each role has private memory and no messaging.
- **Upload before advancing.** The first accepted upload locks the code for this single game. It does not run your code. Advancing without code or with a failing policy ends play. No reset or undo.
- The game waits between advances. Stop at `done`: all roles arrived, 64 steps elapsed, a policy failed or time ran out. Ending your session also ends play.

## Scoring
Maximize ISR, the number of arrivals divided by 4. Roles disappear on arrival. CSR is 1 if all four arrive, otherwise 0. Completed steps count even on early termination, including arrivals on step 64.

## Client (`/app/game_client.py`)
```python
from pathlib import Path
from game_client import GameClient

game = GameClient()
print(game.spec()["action_schema"])
state = game.observe()  # read without moving
print(state["step"], state["done"])

# Once the policy exists, upload once and run until done.
# raw = Path("/app/output/policy.py").read_bytes()
# assert 1 <= len(raw) <= 8192
# game.request("/policy", {"source": raw.decode("utf-8")})  # locks code
# while not state["done"]:
#     state = game.step("advance", expected_step=state["step"])  # one joint step
```

A rejected upload raises `ValueError`. If too large, shorten it and retry. After a lost upload reply, resend identical code before advancing. The first advance initializes the policy. An invalid action or runtime error ends play before that step counts.

`observe()` and `step()` return `step`, `done`, `time_left_s`, `steps_remaining` (None) and `observation["tick"]`. After a stale step or missing step reply, call `observe()` before continuing. The client shows progress only. Role views and scores stay private.

### Observations
Each active role gets only its own `obs[channel][row][column]`, a 3×11×11 nested list of zeros and ones. The role is at `[5][5]`. Rows increase down, columns right.

| Channel | Where the value is 1 |
|---|---|
| `obs[0]` | Obstacles, including the border. Padding beyond it may contain zeros. |
| `obs[1]` | Occupied cells, including your own. |
| `obs[2]` | Your goal, clipped independently on each axis. An edge marker may mean the goal is farther away. |

### Actions and feedback
Return one integer per step. Use `0` to wait, `1` up, `2` down, `3` left, `4` right. All roles choose from the same pre-move state, each using its own view. Moves resolve in fixed order. A blocked or still-occupied cell leaves you in place and costs the step.

Role code runs in restricted Python. Initialization and each decision have a 0.5 s limit, 8 MB allocation limit and recursion limit of 128. Files, network, real time and packages installed in your coding container are unavailable to roles.

## External material
You may use the public client and general-purpose libraries. Network access follows the run's configuration. Report the external material you used. Solve this task using the live episode and your own policy.

Additional rules for this task (stricter than the above): Use only the documented client calls for the live game. Do not probe undocumented endpoints or search for the frozen seed, hidden maps, other roles' observations, reference solutions, task-specific trained policies, private scores, or evaluation recordings. You may test general policies offline on independently created examples. Use package registries only when the run's allowlist permits them.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator (`sim`) and `policy` run in containers of their own and do not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
