# Uniwax · Fixed inventory · islet

Win island 6. Take the key and then reach a seal before the Shadow. Trapping the Shadow also wins. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

This is a single-island variant. The campaign starter on this island is item 6. For this exam your entire inventory is one Meteor Dash (12) and one Unicorn Dash (1). There is no carried inventory or purchase between islands. You can see all cells and the Shadow even when the campaign hides them. Hearts and stars do not affect the score.

- `q,r` moves to an adjacent free hex. Coordinates start at zero. The six offsets are (1,0), (1,-1), (0,-1), (-1,0), (-1,1) and (0,1). Increasing q moves right and increasing r moves down-right.
- `i1,q,r` jumps exactly two cells in a straight line. `i12,q,r` jumps one to three. Each uses that item once. Both can cross obstacles. Only the free landing cell counts.
- `wait` stays in place and yields a turn. After an unfinished turn the Shadow responds. It can alter obstacles or steal a held key by ending adjacent.
- `undo` uses the native B key to restore the previous turn, including the Shadow's response and any spent item. You can undo only once before taking another turn and never after the game ends. The random stream keeps its current position. Undo costs one decision and restores no time or decisions.

The `moves` list gives current destinations, item commands and `undo` when available. You can also send `wait`. An unavailable command in the action schema costs one decision without moving either player. Use the latest list each time.

The board gives `width`, `height`, `player`, `shadow`, `key`, `seals`, `gems`, `hearts`, `items`, `hasKey` and `enemyKey`. `blocked` lists occupied terrain cells and `temporary` lists [coordinate, turns remaining] for barriers. In `mode`, bits 1 or 8 allow gem wins, 2 enables seals and 4 enables trapping (no free neighboring step). `status` and `result` report the outcome.

## Client

Write and run a program using the public Python client. The game waits between calls while the clock runs. Each accepted request advances one decision. You have 14 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("wait", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 185 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
