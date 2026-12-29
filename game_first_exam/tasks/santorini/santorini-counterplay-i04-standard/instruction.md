# Santorini · Counterplay

You control the second seat (`X`, `Y`) on a 5×5 board. The opponent controls `A` and `B` and places `A` before your first action.
Win by moving your current worker up to level 3 or leaving the opponent's current worker with no legal move.

## Rules
- Use the Python client from a program. You may submit multiple actions in a loop. Save your main control script under `/app/output/`. Your live play determines the score.
- No reset. The board advances only on accepted actions. Each action plays your turn and, unless the match ends, the opponent's automatic reply.
- Stop at `done`. The client allows at most 52 accepted actions, including your two placements. A win on the last action counts.
- Score **100 points** for a win and **0** for a loss or unfinished play.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
print(game.spec()["max_steps"])        # Submission limit; legal IDs depend on the current board.
obs = game.observe()                    # Read the current decision without spending an action.
view = obs["observation"]
print(view["board"], view["worker"], view["phase"])
print(view["legal_actions"][:3])        # Each entry contains an action "id" and a "label".
# obs = game.step(chosen_id, expected_step=obs["step"])  # Submit one currently legal string ID.
```

### Observations and actions
- `board` has five rows of space-separated tokens such as `0.` and `2A`. The digit is the height (4 is a blocked dome) and the suffix identifies the occupant or `.` for empty. Row and column indices start at 0 at the top left.
- `seat` is 0 for A/B or 1 for X/Y. `worker` is the current worker (`None` at a native end). `phase` is `place` or `move-build`. Place a worker with a listed string such as `"(0, 0)"`. A normal action is a listed string such as `"Move east, build north"`. The build direction starts from the new position. Place on empty squares in order A, X, B, Y; repeat this worker order for normal turns.
- Moving and building are each to an adjacent square, including diagonals. Workers can move down any number of levels, stay at the same height or go up one level. You cannot step onto an occupied square or a dome. Building raises an empty non-dome square by one level; the vacated square is eligible. Level 3 reached by a move ends the game before building.
- `ply` is the number of completed placement or move-build turns tracked by the board, excluding a winning move that does not advance the turn counter.

`observe()` and `step()` return `observation`, `step`, `done`, `steps_remaining` and `time_left_s`. `step` counts your accepted actions. Reuse the returned step number and choose a new ID from the updated list. An illegal ID or stale step does not spend an action. If a response is lost, call `observe()` before acting again.

The view's `outcome` is `win` or `loss` at a native ending and `None` otherwise, including if time runs out before a result. Only your program receives these views; print or save what you need.

## External material
Network access is open. Do not search for or download solutions, demonstrations, or trained policies for this task.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
