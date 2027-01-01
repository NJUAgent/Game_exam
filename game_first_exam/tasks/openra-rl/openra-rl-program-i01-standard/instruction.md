# Control OpenRA

Write one Python file, `/app/output/solution.py`, defining `act(obs)`. Your controller plays nine Red Alert matches on Singles, three each against the native Turtle, Normal and Rush bots. Build a base, manage your economy and use your forces to defeat the opposing player.

## Rules

Only the saved file is transferred. Each match starts a fresh offline Python process. Use the standard library or dependencies already present in the supplied game image. Packages you install during development do not transfer. Do not make additional model calls. Keep state between callbacks in memory if needed. There are no resets or live queries to the hidden matches.

A match stops at a native result, 30,000 game ticks (20 game minutes) or 20 minutes of elapsed play, whichever comes first. The game continues while your program computes. The last in-budget observation counts. A missing program, runtime error, malformed reply or callback timeout scores zero for that match.

## Observations and commands

The first call receives a playable observation including your mobile construction vehicle. `obs` is the JSON form of `OpenRAObservation`. Inspect `/app/openra_env/models.py` for the full schema. Read `tick`, `map_info`, `economy`, `military`, `units`, `buildings`, `production`, `available_production`, `visible_enemies` and `visible_enemy_buildings`. Use actor IDs for units and buildings, and map cell coordinates for locations.

Return a JSON-serializable list of native command dictionaries. An empty list waits for the next observation. Each reply must fit in 1 MiB including the newline and reach the simulator within 30 seconds, including program startup on the first call. One call can issue multiple orders. Validate their structure with `OpenRAAction(commands=commands)`. A well-formed order can still be ineffective. Check the next observation for its effect.

```python
def act(obs):
    # Syntax example for issuing a move order to one unit.
    if not obs["units"]:
        return []
    unit = obs["units"][0]
    return [{"action": "move", "actor_id": unit["actor_id"],
             "target_x": unit["cell_x"], "target_y": unit["cell_y"]}]
```

## Score

Each match earns 50 points for a win, plus both terms below. Losses, draws and timeouts earn no win points.

- Military efficiency gives `25 * kills_cost / (kills_cost + deaths_cost)`, or 12.5 when both costs are zero.
- Remaining assets give `25 * assets_value / (assets_value + 10000)`. Cash is excluded.

Each opponent contributes one third of your score. All three matches per opponent count equally. The all-wins flag is reported separately.

## External material
During development you may install packages, read installed source code and use public tools or pretrained controllers. Note any external work you use. Do not look up a ready-made solution to this exact task, including reference submissions. Trials are reviewed.

## Resources
Your container: **2 CPUs**, **4 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator (`sim`) and `worker` run in containers of their own and do not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

For a coding submission, the budget covers development, testing and saving /app/output/solution.py. Harbor evaluates the last regular file offline after the deadline. For direct live play, the budget covers all nine matches including startup and decisions. Unanswered matches receive zero. Each match has its own native limits.
