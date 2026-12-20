# Robot Coder · fullsquare

Clear these maps in order. Deliver all parcels on each map. From the second map onward, also return to the starting cell and face the starting direction. Welcome! (map 3) allows 15 symbols, 14 ticks and 0 loops. Four (map 7) allows 13 symbols, 52 ticks and 1 loop. Full Square (map 11) allows 20 symbols, 80 ticks and 1 loop. Reserve one run decision per map. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

Queue one symbol per decision. left (<) and right (>) rotate 90 degrees. go (_) advances one cell. take (,) picks up the parcel directly ahead. drop (.) places it directly ahead. Carry at most one parcel. You can drop on empty floor or its matching target. A filled target (G) stays blocked. Only _ is walkable. F is a wall. Lowercase a-e are parcels and uppercase A-E are targets. grid runs from top to bottom. robot is [column,row,direction], zero based from top left, with 0 north, 1 east, 2 south, 3 west. held shows the carried letter or an empty string.

repeat2 through repeat9 open a loop, and end closes it. Loops may nest. In program a digit opens a loop and ) closes it. Each symbol, including each delimiter, costs one source slot. The loop limit counts opening digits in the source, including nested ones. Each primitive costs one interpreter tick when executed. A loop with count n costs n times (body ticks + 2). For example repeat3, go, end uses 3 slots, 1 loop and 9 ticks. Unbalanced loops, execution errors and exceeding 1024 ticks fail even if all targets were filled.

The robot stays still during editing. No deletion, retries or resets. The separate run action costs one decision but no source slot or tick. It executes the entire program once. To clear a map, fill every target, meet any docking requirement, finish without error and stay within all three inclusive caps shown in limits. Failure ends the exam. On success the next map, if any, appears with an empty queue. Each map has its own program and caps. The decision budget and deadline cover the entire exam. cleared counts completed maps, maps is the total, and level is the published zero-based index including tutorials.

dock is null on the first map. On every subsequent map, dock gives the starting [column,row,direction] of that map. Your final robot pose must match all three values exactly. Include the return trip in the same program as the deliveries. After the last delivery the robot keeps executing instructions. Previously visited maps can recur across exams. Each map starts fresh. Work on one map at a time. Only the current board is visible.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 51 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("right", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 47 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
