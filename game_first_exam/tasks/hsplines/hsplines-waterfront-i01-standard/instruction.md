# Hallucinating Splines — waterfront

Manage one city for 120 simulated months. Maximize final population and city score.

**Offline manual.** `/app/city_manual.md` covers command syntax, prices, map IDs, growth, finances, scoring and troubleshooting. List sections with `grep -n '^## ' /app/city_manual.md`. Read §4 on power and transport with `sed -n '/^## 4 /,/^## 5 /p' /app/city_manual.md`.

## Rules

- Start with 20,000 funds and 1024 commands. Run Python in `/app`. Scripts share one city and can issue multiple commands. Print observations as needed. No reset or file submission.
- Zone land for housing and jobs. Development depends on power, transport and demand. Building costs money immediately. Only `advance N` moves time (1–24 months, capped at the remaining term). Taxes and maintenance settle annually.
- If an advance ends at zero funds, `zero_funds_months` increases by the actual months advanced. A positive ending balance resets it. Reaching 12 means bankruptcy, even in the final month.

## Scoring

Complete the term without bankruptcy for reward **1**, even on the last command. Bankruptcy or ending early (including time or command limits) earns **0**. Only finishers enter two separate rankings by population and city score (0–1000), highest first with ties (§7). An empty city can finish with 0 people and 500 points.

## Client (`/app/game_client.py`)

~~~python
from game_client import GameClient
from city_tools import buildable, tiles

game = GameClient()
grammar = game.spec()["action_schema"]
state = game.observe()
city = state["observation"]
print(city["stats"], city["months_remaining"])
grid = tiles(city)
sites = buildable(city, "residential", limit=3)
print(sites)

# Example only. Placement spends one command and may cost funds.
# if sites and not state["done"]:
#     x, y = sites[0]
#     state = game.step(f"place residential {x} {y} brp", expected_step=state["step"])
#     city = state["observation"]
#     print(city["feedback"], state["steps_remaining"])
~~~

### Observations

`observe()` and `step()` return `step`, `done`, `steps_remaining`, `time_left_s` and `observation`. Stop on `done`. Read `city["stats"]` for `population`, `score`, `funds`, `demand`, `census`, `budget` and `evaluation`. Read the 120×100 map at `grid[y * 120 + x]` from the top left (§2).

### Actions and feedback

Use `place` for one tool, `batch` for up to 50 placements, `line` or `rect` for networks, `tax` and `budget` for policy, and `advance` for time (syntax in §1). Each accepted command costs one step, even on failure. A building can succeed while automatic connections fail. Check `city["feedback"]` and any `auto_actions` (§3). Invalid syntax or a stale step raises `ValueError` without acting. After rejection or a lost response, call `observe()` before retrying. Reads cost only wall time.

## External material
You may install packages, read installed code, and use public tools and pretrained controllers. Note any external resources used. Do not look up or download a ready-made solution to this exact task, including reference solutions. Network access is open.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1200 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
