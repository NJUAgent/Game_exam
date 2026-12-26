# POGEMA · 16-role navigation

Write one Python policy for 16 roles on a 16×16 grid. Get as many roles as possible to their own goals.

## Rules
- Save `/app/output/policy.py` (1–8,192 UTF-8 bytes). Define `Policy()` with `act(self, obs)`. Each role has private memory, no messaging and a fresh instance each game.
- Practice as often as time allows on maps 0–63. **Register your candidate separately.** Saving or practicing alone earns zero.
- You may replace the candidate until you finish or your session ends. Either event seals the last accepted candidate and stops practice. After the session, that code automatically plays ten unseen maps once each, without edits or restarts.

## Scoring
Maximize mean ISR over the ten formal games. Each game ends at 64 steps or when all roles arrive. Roles disappear on arrival. ISR is arrivals divided by 16, including step 64. CSR is 1 if all 16 arrive and 0 otherwise. A policy error or invalid action scores zero for that formal game. Practice scores do not count.

## Client (`/app/game_client.py`)
```python
from pathlib import Path
from game_client import GameClient

game = GameClient()
print(game.spec())    # roles, practice_maps, formal_games
print(game.status())  # reads status without starting a game

# Once the policy exists, run only the calls you intend.
# raw = Path("/app/output/policy.py").read_bytes()
# assert 1 <= len(raw) <= 8192
# source = raw.decode("utf-8")
# game.request("/practice", {"index": 0, "source": source})  # replaces active practice
# game.request("/stop", {})                        # ends practice early
# game.request("/candidate", {"source": source})  # replaces the candidate on acceptance
# game.request("/finish", {})                     # irrevocably seals a registered candidate
```

Both source requests test construction and one action on a synthetic view. A rejected request raises `ValueError` and preserves the candidate. If a reply is lost, check `game.status()` for `sealed`, `time_left_s` and `candidate_sha256` (`None` until registered). Compare the digest with `hashlib.sha256(raw).hexdigest()` after importing `hashlib`.

Practice advances automatically. Poll the status field `practice` (initially `None`) for `index`, `attempt`, `steps` and `state`. When `running` ends, read `arrived`, `ISR` and `CSR`. Only `completed` gives a full result. `stopped`, `sealed` and `policy_error` show progress through the last completed step. Formal games give no live feedback.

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
Use the documented practice client and your own policy. Report external material used. Network access follows the run configuration.

Additional rules for this task (stricter than the above): Use only the documented client calls for the live game. Do not probe undocumented endpoints or search for the frozen seed, hidden maps, other roles' observations, reference solutions, task-specific trained policies, private scores, or evaluation recordings. You may test general policies offline on independently created examples. Use package registries only when the run's allowlist permits them.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator (`sim`) and `policy` run in containers of their own and do not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Your practice, coding and registration share this wall-clock budget. Check the trial clock in /run/rcb-limits/usage.json. On expiry the last registered candidate is sealed. All ten formal games use a separate execution budget after your session ends.
