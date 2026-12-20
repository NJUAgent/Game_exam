# Uniwax · islet

Win island 6. Take the key and then reach a seal before the Shadow. Trapping the Shadow also wins. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

Every decision is one turn. Choose a string from moves or use wait. A plain q,r string moves to an adjacent free hex. i1,q,r consumes item 1 to jump exactly two hexes in a straight line. i12,q,r consumes item 12 to travel one to three hexes in a straight line. Both can cross obstacles. Only the landing cell counts. Unavailable destinations in the action schema act as wait. No undo.

Coordinates are zero-based, with (+1,0) right and (0,+1) down-right. The six offsets are (1,0), (1,-1), (0,-1), (-1,0), (-1,1), (0,1). The state gives width, height, player, shadow, key, seals, gems, remaining items, hasKey, enemyKey, hearts (optional), blocked cells and temporary barriers as [coordinate,remaining turns]. Mode bits 1 or 8 enable gems, 2 enables seals and 4 enables trapping (no legal neighboring step). The opponent responds after each unfinished turn, may alter obstacles and can steal a held key by ending adjacent. Some islands have moving hazards or gems. Check moves again each turn.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 14 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
