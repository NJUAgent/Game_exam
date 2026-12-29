# Lix · Split Rescue

Guide all twelve lix from two hatches to the common exit. Lix walk on their own. The hatches feed separate routes and both groups use the same skill inventory.

## Rules

- Drive the game with Python. Your program can send multiple actions in a loop.
- You have one attempt, no reset and at most 1,200 commands. The live score is `100 × min(saved, required) / required`. No submission file is required.

## Client (`/app/game_client.py`)

```python
from game_client import GameClient

game = GameClient()
print(game.spec()["action_schema"])
obs = game.observe()  # Read without spending a command or advancing the game.
state = obs["observation"]
print({k: v for k, v in state.items() if k != "image_png_base64"})
game.save_image(obs, "/app/output/lix.png")  # Current native map as PNG.

# Syntax examples. Choose actions from the current map and state.
# obs = game.step("WAIT 1", expected_step=obs["step"])
# obs = game.step("ASSIGN BUILDER 0", expected_step=obs["step"])
```

### Observations

The map image uses native pixels, with x increasing right and y increasing down from the top-left. Each entry in `state["lix"]` gives a visible active lix's stable `id` (starting at 0), foot coordinates `x` and `y`, `facing` (`left` or `right`) and current `activity`. `skills` gives remaining counts by skill name. `saved`, `required`, `out` and `in_hatch` track rescues, the target, unsaved lix still on the map and lix yet to emerge. `tick` is the native update number.

### Commands

| Command | Effect |
|---|---|
| `WAIT N` | Advance N native updates, from 1 to 15, stopping early at a native ending. Lix normally runs at 15 updates per second. |
| `ASSIGN SKILL ID` | Assign an uppercase skill name to one currently active lix by ID before the next update. If accepted, advance one update. |

`BUILDER` builds a rising staircase, `PLATFORMER` lays a mostly horizontal platform, `BASHER` cuts a horizontal tunnel and `DIGGER` digs straight down. `BLOCKER` turns back other lix and `WALKER` can release a blocker or turn a walker. Steel cannot be dug or bashed.

Each command returns one snapshot. For a well-formed assignment that Lix refuses, `accepted` is false. The command spends one action and does not advance the native tick. Use `saved` to track rescue progress and `solved` to check native success. Stop when the top-level `done` is true, which can also indicate an exhausted budget. Track `steps_remaining` and `time_left_s`. If a reply is lost, call `observe()` before submitting another command.

## External material
Use only the materials already available in your container. Do not search for or download solutions, demonstrations, or policies. External network access is limited to the model API.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1200 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
