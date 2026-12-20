# PUZZLATORY · relay

Room 16 — Visit the time inverter and trigger four or more gravity flips. Room 2 — Power the slot and enter the open exit. Room 6 — Open the exit using the time-inverted slot while you are reversed in time. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

The goal above is the exam condition. Some rooms test an intermediate objective. When the specified objective is reached, the next listed room starts automatically. Finish every listed objective for reward 1. Death, paradox, a closed return timer or leaving a room before its objective ends the run. No manual retry. All rooms in this exam share the decision budget.

Use W to wait, L or R to walk, U to jump, and S to pick up or drop a nearby cube. Combine as UL, UR, SL, SR, SU, SUL or SUR. Append a colon and 1 to 120 ticks, for example "UR:6". Each tick is a native 30 ms update including any pauses during gravity changes. Keys stay held for that action. Release jump or grab by omitting that key for at least one active tick before pressing again. A jump begins on the ground. Walk close to a cube and face it or stand above it to pick it up. The held cube follows the facing side. Dropped cubes activate matching slots. Time-inverted cubes work on inverted slots only. Contact with a gravity inverter flips vertical motion, with a cooldown. Contact with a time inverter reverses the timeline and changes the time direction of a carried cube. Avoid removing support from a past self.

The 16 by 12 rows use # for 50-pixel blocks and dots for air. Coordinates are in pixels from the upper left and increase right and down, even when gravity is reversed. Hero is [x,y,vertical speed,grounded,facing left,gravity reversed,time reversed,held cube id or 0]. Visible cubes give [id,x,y,gravity reversed,time reversed,holder id or 0]. Slots give [x,y,time reversed,active]. Gravity and time are lists of inverters [x,y,active]. Flips counts gravity reversals, visited counts distinct time inverters contacted, exit is [x,y,open]. Frame is elapsed ticks, countdown gives the remaining native timer in milliseconds for return rooms or null. Level and levels use original zero-based indices. Cleared, status, won and lost track exam progress.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 38 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("R:5", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 55 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
