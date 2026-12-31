# ReconChess / ReconChess-LocalGame-v1

Capture the opposing king before the opponent captures yours. Use the feedback for your own seat only. Each turn has a sense phase (a square such as `e4` reveals a 3 by 3 neighborhood) and a move phase (a UCI string such as `e2e4`). The action `pass` skips either phase. Inspect `phase`, `sense_actions`, `move_actions`, `sense_result`, `last_move` and `opponent_capture`. A candidate move can be blocked or shortened by a hidden piece. The native limit is 120 full turns. Only a win earns credit.

One episode, at most 240 actions, no resets.

Use the live service through `/app/game_client.py`:

```python
from game_client import GameClient
game = GameClient(startup_timeout=120, request_timeout=75)
print(game.spec())
obs = game.observe()
print(obs["observation"])
# obs = game.step(action, expected_step=obs["step"])
```

The public envelope contains step, done, steps_remaining and time_left_s. Each action requires the current expected_step and a request_id; the client creates an ID if omitted. Retry a lost response only with the same ID and identical payload. The service deduplicates it without advancing the environment again. Only spec, observe, status and submit are available. Agent-written output files do not determine scores.

### Invalid input

The service rejects malformed strings (for example, `z9`) without using a step. A well-formed command for the wrong phase (for example, `e2e4` during sense), or a move outside the available choices, uses one step but leaves the board and phase unchanged. A legal request may still be shortened or blocked by a hidden piece. Check the returned phase before continuing.

## External material` above).

## External material
The network is open. You may install packages and use public tools or general game-playing methods. Say in your notes what you used. Do not look up a ready-made solution, seed, map or action sequence for this exact task, including reference solutions. Obtain the game state only through the documented service endpoints.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 900 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
