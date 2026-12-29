# Hive · Planning

You control the blue side (0) on an empty hex board. Surround the green side's (1) Queen on all six neighboring hexes before your own Queen is surrounded.

## Rules
- Use the Python client from a program. You may submit multiple actions in a loop. Save your main control script under `/app/output/`. Your live play determines the score.
- No reset. The board advances only on accepted actions. Each action plays your turn and, unless the match ends, the opponent's automatic reply.
- Stop at `done`. The game ends on a surround or as soon as either side completes 250 turns. You move first, so your 250th action also reaches the client limit. A surround on that action counts.
- Score **100 points** for surrounding only the opposing Queen. A loss, a draw (both Queens surrounded or neither surrounded at the turn limit), or unfinished play scores **0**.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
print(game.spec()["max_steps"])        # Submission limit; legal IDs depend on the current board.
obs = game.observe()                    # Read the current decision without spending an action.
view = obs["observation"]
print(view["pieces"], view["reserve"], view["turns"])
print(view["legal_actions"][:3])        # Each entry contains an action "id" and a "label".
# obs = game.step(chosen_id, expected_step=obs["step"])  # Submit one currently legal string ID.
```

### Observations and actions
- Each `pieces` entry is `[x, y, side, piece_type]`. The coordinate system uses staggered rows. East and west change `x` by one. Neighbors in each adjacent row use `x-1` and `x` on even rows and `x` and `x+1` on odd rows. `seat` is your side. `reserve` gives remaining counts by piece type and `turns` gives completed turns, both indexed by side.
- Choose an exact ID from `legal_actions`. Examples of the format are `place_(0,0)_Ant`, `move_(0,0)_(1,0)` and `pass`. Each accepted action completes one turn. `pass` is listed only if there is no placement or move.
- Each side starts with one `Queen`, two `Spider`, three `Hopper` and three `Ant` pieces. Place the Queen by your fourth turn if possible. Until you place it, you cannot move pieces already on the board. The hive must stay connected. Pieces of either side count toward a surround.
- Blue opens at `(0,0)` and Green places next to it. Later placements must touch a friendly piece and no enemy pieces. Place only on empty hexes.
- To move, you must be able to lift the piece without splitting the hive and land on an empty hex connected to the hive. Movement may touch enemy pieces.
- `Queen` slides one hex. `Ant` slides one or more steps. `Spider` slides exactly three steps without revisiting a hex; each step must share an occupied neighbor between its start and end.
- Each slide goes to an adjacent hex. Before each step, both its source and destination must each have at least two empty neighbors. `Hopper` ignores this sliding restriction: jump in a straight line over one or more consecutive pieces to the first empty hex.

`observe()` and `step()` return `observation`, `step`, `done`, `steps_remaining` and `time_left_s`. `step` counts your accepted actions. Reuse the returned step number and choose a new ID from the updated list. An illegal ID or stale step does not spend an action. If a response is lost, call `observe()` before acting again.

The view's `outcome` is `win`, `loss` or `draw` at a native ending and `None` otherwise, including if time runs out before a result. Only your program receives these views; print or save what you need.

## External material
Network access is open. Do not search for or download solutions, demonstrations, or trained policies for this task.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
