# PettingZoo Chess / v0.2 Candidate

Write and run a Python controller to try to win as White. The Italian opening has already been played for eight half-moves. Black uses Stockfish 17.1 on one thread with a request budget of 512 nodes per move.

## Rules

- Use the supplied GameClient in your controller to read the board and submit moves. A single program may play multiple turns.
- Write your files under `/app`. Save your main controller under `/app/output` for review. The score comes from the game you play.
- You have one game, at most 128 White decisions and no reset. Stop when `done` is true.
- Checkmating Black earns 100 points. A draw declared by the game earns 50. A loss, an illegal move ending the game, or any unfinished game, including at the decision or time limit, earns 0.

## Client (`/app/game_client.py`)

```python
from game_client import GameClient

game = GameClient()
snapshot = game.observe()  # read one snapshot without spending a decision
board = snapshot["observation"]
print(board["board_ascii"], board["legal_moves"])

# Choose an action ID from legal_moves and pass it as a string.
# snapshot = game.step(chosen_id, expected_step=snapshot["step"])
```

`board_ascii` shows ranks 8 through 1 and files a through h. `board_fen` is the full public position in FEN format. `legal_moves` maps action ID strings to absolute UCI moves, including promotion suffixes. `move_history_uci` lists all played moves, and `last_round_moves` lists the latest actions with actor, ID and move.

The enhanced observation includes the original white-view 8 x 8 x 111 Boolean tensor (`native_observation`) and 4,672-entry integer `action_mask`, both as JSON lists. Use `legal_moves` to select an action. An ID from `"0"` through `"4671"` outside the current legal set ends the game. An invalid action string outside that ID set is rejected before play advances.

A step plays your move and, if the game continues, one Black move. The response contains one updated snapshot. `step` counts accepted White decisions and `steps_remaining` counts the remaining decisions. If a response is lost or the step is stale, call `observe()` before choosing your next action. A terminal snapshot can retain native mask entries. Always check `done` before moving.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

Additional rules for this task (stricter than the above): Write and run your own controller during this session. Use the supplied GameClient for game communication. You may use the Python standard library and preinstalled general-purpose tools. Do not search the web, fetch files or packages, or use existing chess engines, chess libraries, opening books, tablebases, pretrained chess agents, solutions, or private evaluator files.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget covers writing, testing, model deliberation and waiting for replies. The simulator stops accepting decisions at the monitor deadline. A decision accepted before the deadline can finish. The episode is graded as it stands. Use GameClient's time_left_s or the deadline in /run/rcb-limits/usage.json.
