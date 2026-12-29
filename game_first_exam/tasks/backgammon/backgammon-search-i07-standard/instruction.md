# Backgammon

**Task.** Play classic backgammon with fifteen checkers per side against the strongest frozen search opponent. You control seat 0. Win the match through the client.

## Rules

- Use a Python program to play one match against the built-in opponent. You can call the client repeatedly in a loop. The game advances only on valid submissions, and there is no reset.
- A native win scores 100. A draw, loss or incomplete match scores 0.
- The client accepts up to 1500 actions. An action that ends the native match at this limit still counts. No file submission is required.
- The engine ends the match when the two sides together exceed 500 ordinary turns. An extra move on doubles does not increment this counter. If neither side has borne off all checkers, the result is a draw.

## Client

```python
from game_client import GameClient

client = GameClient()
print(client.spec())                  # Protocol and action budget
result = client.observe()             # Read without advancing the game
view = result["observation"]
print(view["board"], view["legal_actions"])
# Call client.step(chosen_id, expected_step=result["step"]) with a listed ID.
```

## Observations

`board` is native ASCII with `x` for seat 0, `o` for seat 1 and dots for empty slots. For X, the top positions are 12 down to 1 from left to right, and the bottom positions are 13 through 24. O numbers positions in reverse. Digits in a stack indicate its size when it exceeds five. `Dice` shows the current roll, `Bar` lists captured checkers, and `Scores` counts borne-off checkers. Legal labels list checker moves using the moving side's point numbering, `*` for a hit and `Off` for bearing off. Doubles can require two consecutive submissions.

Bring all your checkers home and bear them off before the opponent. A lone opposing checker can be hit, and a checker on the bar must reenter before other checkers move. The engine rolls the dice and enforces legal moves and passes.

Your program receives the observation; print the fields you need. `seat` is your player index. `outcome` is null until the engine ends the match, then it is `win`, `draw` or `loss` from your seat's perspective.

## Actions and feedback

Submit one `legal_actions` entry's `id` as a string. `step` returns the same fields as `observe` after your move and any intervening opponent moves or dice rolls. Re-read the current legal list after every action. Stop when `done` is true: the game ended or a budget was exhausted. `step` counts accepted actions and `steps_remaining` is the remaining submission budget. If a request fails, read the latest observation before submitting again. Invalid actions do not advance the board.

## External material
Use the installed tools and the supplied game client. Do not look up or download solutions, demonstrations or policies.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
