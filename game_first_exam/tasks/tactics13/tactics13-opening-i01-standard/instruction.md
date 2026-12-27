# 13s Tactics · opening

On board 2, capture at least 1 of the 1 rival pieces and retain at least one ally. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

On each decision choose a triple from moves. Concatenate its three digits into a string, e.g. [0,3,5] means action 035. Digits are the current ally index, destination column and destination row, all zero-based. The 9 by 9 grid starts at top left. Selecting the destination of a rival captures it. The native move list accounts for piece types, obstacles and facing restrictions. Unlisted triples waste a decision without moving. Re-read moves after every action.

allies and rivals list [column,row,type,facing]. walls lists blocked cells. ticks counts legal moves in this episode. The 13-second turn is simulated at half a second per legal move. After every 26 moves the native opponent responds for up to seventeen scheduled updates. No real-time input is needed. The task ends on achieving the objective, losing all allies, having no legal move or exhausting the decision budget.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 16 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("000", expected_step=state["step"])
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
