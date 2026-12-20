# WitnessBench Planning · fv04 then tw13

Solve ten new line puzzles in order. The first five use fv04 and the next five use tw13. Only the current board is available. The game advances automatically after each accepted confirmation. A header shows the active set, total clears and remaining actions.

**Drive the game with a program.** Write your controller in `/app/output/gen.py`, read the returned board text and issue actions. Nothing is put into your context automatically.

## Client (`/app/game_client.py`)

```python
from game_client import GameClient

client = GameClient()
spec = client.spec()                       # enum action grammar
obs = client.observe()                     # {'step': 0, 'done': False, 'observation': {...}}
print(obs['observation']['board'])         # the board as text

if not obs['done']:
    reply = client.step('ACTION1', expected_step=obs['step'])
    print(reply['step'], reply['done'])
```

`step(action, expected_step)` is synchronous: the simulator advances one action and returns the new observation. Reuse `reply['step']` as the next `expected_step`. A stale `expected_step` rejects the request; observe before acting.

## Board and controls

Read the text in `observation.board`. It shows the current grid, path, cursor, start, end, mandatory dots when present, cell contents, broken edges and action counts. Coordinates are zero-based (row, column) from the upper left. Each cell is named by its upper left intersection. A grid of N by M intersections encloses (N − 1) by (M − 1) cells. `progress` counts cleared boards and `won` reports success.

- `ACTION1`, `ACTION2`, `ACTION3` and `ACTION4` move up, down, left and right, respectively. Draw one path from the start to the end. Moves outside the board, over broken edges or onto older nodes of the path are blocked. Moving to the immediately preceding node retracts the last edge.
- `ACTION5` checks the current path. A rejected confirmation returns the path to the start. `RESET` restarts this board and preserves cleared boards.
- Regions are orthogonally connected components of cells after removing connections across every edge of the current path. Broken edges block the cursor but do not divide regions. Diagonal contact does not connect cells.

## Set 1 · fv04

Every region containing at least one wattle must contain at least three cells and must contain no complete 2×2 block of cells anywhere in that region. Multiple wattles can share a region. Unmarked regions are unrestricted.

## Set 2 · tw13

The final path must contain every mandatory dot. Dots are checked on the confirmed path, so retracting across one can remove it. For each region compute the sum of these error counts.

- If squares of k distinct colors occur, count max(0, k − 1) errors.
- For each star color present in this region, count the absolute difference between the number of those stars and two. Ignore squares when counting stars, including squares with the same color.
- Each numbered triangle cell contributes one error if the number of its four sides traversed by the path differs from its number. A perimeter side counts only when the path uses that edge.

Every region must have exactly as many errors as it contains erasers. An eraser always requires an error in that region. Erasers cannot excuse missing dots.

## Scoring and limits

Each of ten maps earns one point independently on an accepted confirmation. The primary metric is the number solved divided by ten. The success flag requires all ten. Use `SKIP` to forfeit a map for zero and move to the next. Reaching 300 actions on one map without solving it also advances for zero. No map can be revisited. A successful confirmation on action 300 counts. Resets, blocked moves and incorrect confirmations count as steps. The episode ends after the tenth map, 3,000 actions or the shared session deadline. Unattempted maps earn zero. Stop when `done` is true.

Use the client to obtain exam boards as you play. You may inspect the original public WitnessBench code and use general tools. Do not retrieve these frozen exam layouts, task-specific hints or answer files from another source.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 165 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
