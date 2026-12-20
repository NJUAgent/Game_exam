# WitnessBench · fv01 → tw13 → fv04

Solve all 15 line puzzles in at most 257 actions across the entire series. There are 3 sets of five levels. When a set ends, the next begins automatically with a new hidden rule. The header tells you which set you are in, how many levels you have cleared and how many actions remain overall.

Draw a path from the start to the end and confirm it. The grid markings and the game's responses are your clues to each rule. Every action costs one step, including blocked moves, rejected confirmations and resets. Plan how much of the common budget to spend experimenting.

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

## Actions

- `ACTION1`-`ACTION4` move the path tip. A blocked move changes nothing.
- `ACTION5` checks the level rule; a rejected check resets the drawn path to the start.
- `RESET` restarts the current level; levels already completed are kept. A RESET with nothing drawn yet on the level is counted but changes nothing.

## Observation

`observe()` returns `board`, the level as text: the grid with the start, end, drawn path and cursor, a legend of every glyph, cell contents and broken edges, the action budget and the Actions block (use counts and no-op rates per move). The rule itself is never shown; you discover it by playing. `progress` is `levels_completed/win_levels`; `won` turns true once all levels are done.

## Scoring

Every solved map earns the same credit. Your score is the number of solved maps divided by the total map count. Only a full clear sets `won`.

## Limits

You have one episode, 257 actions in total and at most 300 actions per level. Whichever budget expires first ends the episode. A reset affects only the current level and restores no actions. No extra submission is required.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
