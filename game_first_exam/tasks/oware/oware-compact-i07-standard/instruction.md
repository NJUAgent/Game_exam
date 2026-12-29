# Oware

**Task.** Play a compact match with four houses per player and three seeds per house. You control seat 1. Win the match through the client.

## Rules

- Use a Python program to play one match against the built-in opponent. You can call the client repeatedly in a loop. The game advances only on valid submissions, and there is no reset.
- A native win scores 100. A draw, loss or incomplete match scores 0.
- The client allows at most 1000 accepted submissions. The engine also has a 1000-move history bound counting both players. An action that ends the native match at this limit still counts. No file submission is required.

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

`board` is the native `to_move | score0 score1 | seeds...` string. The seeds are ordered as player 0's houses A onward, then player 1's houses a onward. The legal labels name houses on your side.

Sow seeds from a chosen house around the circle in that order, skipping the source house if you come around again. Capture from the opponent's side by ending on a house with two or three seeds and collecting consecutive qualifying houses backwards. The native rules require feeding an empty opposing side when possible and disallow captures that would empty the entire opposing side. If a position repeats or the next player has no legal action, each side collects its remaining seeds. Capturing more than half the seeds wins; an equal split is a draw.

Your program receives the observation; print the fields you need. `seat` is your player index. `outcome` is null until the engine ends the match, then it is `win`, `draw` or `loss` from your seat's perspective.

## Actions and feedback

Submit one `legal_actions` entry's `id` as a string. `step` returns the same fields as `observe` after your move and any intervening opponent moves. Re-read the current legal list after every action. Stop when `done` is true: the game ended or a budget was exhausted. `step` counts accepted actions and `steps_remaining` is the remaining submission budget. If a request fails, read the latest observation before submitting again. Invalid actions do not advance the board.

## External material
Use the installed tools and the supplied game client. Do not look up or download solutions, demonstrations or policies.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
