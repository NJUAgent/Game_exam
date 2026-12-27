# Zuma · bridge

Reduce the chain to 14 or fewer marbles, with at least one match removing 4 or more. A full clear also wins. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

Start after all 30 marbles have entered the course. Click by giving the angle in degrees as a string, from "0" to "355" in increments of five. Angles increase clockwise from right. "90" points down and "270" points up. Use "wait" to advance without clicking. Each action plays 45 frames at 60 Hz. The center is at (500,350) in a 1000 by 700 field, with x growing rightward and y downward. A launched marble moves ten pixels per frame and contacts the first marble within 40 pixels. Chain marbles keep moving during the flight.

The observation shows chain entries [color,x,y] in native array order, initially from front to back, plus the current loaded color and the next one. Colors r, g, b and y mean red, green, blue and yellow. Aim slightly ahead. A hit inserts the launched marble into the chain. The engine checks for a contiguous group of three or more of one color at the collision. Matches shorten the chain. Leftover marbles keep moving along the spiral. A miss consumes the loaded color. New colors follow a fixed stream per exam.

left is the current chain length, hits counts contacts, pops counts turns with a match, removed counts all removed marbles including inserted ones, and largest is the largest removal on one turn. lead tracks the most advanced marble in path units. It normally advances by 4.5 per turn and reaching 191 loses. Meet the objective before losing.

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
    state = game.step("180", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 145 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
