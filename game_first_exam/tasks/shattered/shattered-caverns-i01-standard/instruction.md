# Shattered Pixel Dungeon · Static scouting · caverns

This single-floor variant measures route planning with partial visibility. The hero flies and the actor scheduler is paused. Enemies, hunger, combat and ground traps pose no risk. The symbolic map uses native field of view. You are graded only on sampling distinct piles and reaching the stairs, independent of campaign survival.

Collect loot at 5 distinct floor locations and reach the down stairs on floor 12.

Explore a single Shattered Pixel Dungeon floor as a flying scout. Reach the down stairs after taking one sample from each of enough distinct loose item piles to meet quota. You earn 1 for reaching the stairs with enough samples. Before completion you earn 0.3 times the fraction of the quota collected, capped at 0.3. A zero quota awards points only at the stairs. Your score survives the time or step limit. You cannot reset.

## Observations

Read grid from top to bottom and left to right. Coordinates x and y give your current column and row, both zero-based. The map shows terrain seen so far through the original field of view. Unknown cells are ?, blocked cells #, traversable ground ., automatic doors +, the entrance <, the down stairs > and available loose piles *. The scout does not replace the symbol on the map. The remaining fields are depth, quota, taken, pack and stairs. The pack lists samples taken. The stairs flag is true only while standing on the down stairs.

## Actions and feedback

Move one tile with N, NE, E, SE, S, SW, W or NW. North decreases y and east increases x. Diagonal movement is allowed if the destination is passable. Doors open when entered. Flight avoids traps and floor effects while keeping the same passable cells. Enemies and hunger are paused. Send take while standing on * to collect one sample. A tile counts only once. Chests are excluded. There is no equipment or consumable command. Visiting the exit early lets you keep exploring.

Each decision costs one step, even when a wall blocks movement or no sample is present. Read the returned coordinates and pack to check progress. The episode finishes as soon as both the required count and staircase condition hold.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 73 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Choose a valid action string before advancing.
# state = game.step(action, expected_step=state["step"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 55 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
