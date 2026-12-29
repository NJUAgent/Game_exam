# Untrusted · Lasers

Cross the laser field and reach the exit alive. Inspect the original JavaScript level, submit one edit, then control Dr. Eval.

## Rules

- One attempt, no reset or retry. You have 256 commands including the edit. Thinking pauses the game, not your session budget.
- A native exit while alive gives 100 total, regardless of route. Otherwise, progress is sampled after surviving controls: 25 per threshold reached alive at x+y ≥ 19, 37 and 55. Death ends play. A malformed edit payload, guest execution failure or failed level validation ends play with zero.

## Client

```python
import base64, json
from game_client import GameClient

game = GameClient()
obs = game.observe()  # read-only
view = obs["observation"]
print(view["source"], view["board"], view["player"], view["inventory"])

def submit(parts, obs):
    data = json.dumps(parts, ensure_ascii=False).encode("utf-8")
    action = "EDIT " + base64.b64encode(data).decode("ascii")
    assert len(action) <= 3800
    return game.step(action, expected_step=obs["step"])
```

## Edit and actions

Pass `submit` a list of 2 replacement strings or nulls in source order. Replace only the contents of each `#BEGIN_EDITABLE# ... #END_EDITABLE#` block or `#{# ... #}#` inline region. Use a JavaScript string for each replacement or Python `None` to retain its original contents. The first submitted edit is final.

First block: `map, player, x1, y1, x2, y2, color, angleInDegrees, length, centerX, centerY` for each laser. Second: `map, player` after creation. `lasers` gives geometry, not hidden colors.

Each replacement runs as a separate function in a persistent 16 MiB JavaScript VM. Local declarations stay in their function; callbacks can capture them. Use the public game methods shown in the source, not private fields, browser globals or external modules. Native forbidden-word and map checks apply. Each invocation has 2 seconds and 4,096 API calls. `map.getPlayer()` returns the player. Coordinates are `[x,y]` from the top left; `board[y][x]` gives the tile type. `drawing` lists edited canvas operations as `[method, arguments, strokeStyle, fillStyle]`.

After the edit, use `obs = game.step("R", expected_step=obs["step"])` for example. `U D L R` move, `W` waits and `Q` uses the function phone when available. Native turns apply; game timers advance 25 ms per control. A blocked move still spends a command. Wrong-phase commands spend a command without applying it. `edit_locked`, `command_status`, `message`, `score`, `dead` and `exited` are in `obs["observation"]`. Reward is the score change. Stop at `obs["done"]`; use `game.observe()` to resync after a lost reply.

## External material
Use only the materials already available in your container. Do not search for or download solutions, demonstrations, or policies. External network access is limited to the model API.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1200 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
