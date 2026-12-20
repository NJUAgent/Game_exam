# Hungry Geese · win rate

Write one Python controller in `/app/output/` and play the full 20-match series. You are seat 0 against three opponents. Each block of five matches uses a different lineup. The first includes a basic opponent and a route planner alongside a three-move searcher. Later lineups add more opponents that predict head collisions, territory and future escape paths. Each opponent chooses independently from the public board. Elimination or a native match end advances the series immediately.

Each outright first place earns 5 points. Your native score must be strictly higher than every rival's at the end of the match. The engine ranks survival time first and body length second. A tie for first, early elimination while opponents keep playing, an unfinished match and all unplayed matches earn zero. The primary metric `win_rate` is outright wins divided by 20.

## Rules and controls

- Move NORTH, EAST, SOUTH or WEST on a wrapping 7-row by 11-column board. Each cell is `row * 11 + column`.
- `geese` lists bodies by seat, head first. An empty body means elimination. `food` lists edible cells. Eating grows your body. Every 40 turns each goose loses a segment.
- Avoid immediate reversals, occupied cells and simultaneous head collisions. All geese move together.
- Each match lasts up to 199 turns. `match` is one-based. Clear match-local memory when it changes. The observation's `step` resets to zero. `tier` gives the difficulty block, `opponents` lists the three policies by seat and `last_result` holds the latest completed match or null.

## Client

Use the public Python client for up to 3,980 decisions. The game waits between calls. Each accepted action advances one turn. There is no reset. Use the outer step for every call and stop on the outer `done`.

```python
from game_client import GameClient

game = GameClient()
state = game.observe()
while not state["done"]:
    obs = state["observation"]
    move = choose_move(obs)  # implement your controller
    state = game.step(move, expected_step=state["step"])
```

Check `steps_remaining` and `time_left_s`. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
