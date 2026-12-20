# Quantum Game with Photons · resonance

Resolve dense splitter networks and a first coupled interferometer. Each of four boards earns 0.25 when solved. Progress survives the decision or time limit. The task ends on the fourth pass.

## Rules and controls

Control optical sockets on one map at a time. The zero-based coordinate (x, y) is column x in grid row y, measured right and down from the top left. The grid contains air (.), one source (> ^ < v), omnidirectional detectors (D), exclusion cells (X), mirrors (/ or backslash), splitters (+ or -), and glass (g). All positions outside sockets are fixed.

Each key in sockets maps to [x, y, kind]. Send the key alone as an action to cycle that cell. An M cycles through air, slash mirror, backslash mirror, then air. A P cycles through air, +, -, then air. A G toggles between air and glass. The current grid shows each actual setting. Keys in spec() that are absent on the current map consume one step without effect.

A pulse begins with unit amplitude in the source direction and advances one cell per tick. A slash mirror exchanges east and north, and west and south. A backslash mirror exchanges east and south, and west and north. Mirrors multiply amplitude by -1. A + splitter reflects like a slash and a - splitter like a backslash, each transmitting straight with amplitude factor 1/sqrt(2) and reflecting with factor i/sqrt(2). Glass multiplies amplitude by i. Add simultaneous amplitudes at the same position and outgoing direction before squaring the magnitude. Detectors, exclusion cells, the source and edges absorb incoming light. The simulation stops when light vanishes or after 1000 ticks, dropping intensity below 0.00001.

Use fire to evaluate the current settings. Each detector must absorb more than 0.01 probability, their total must exceed 0.99, and all X cells together must absorb less than 0.01. The reading gives hits (i=x, j=y, probability), forbidden probability, traced segments [x1, y1, x2, y2] and won. A miss lets you continue. Editing clears the reading. In NEXT status only fire advances to the next map, other keys consume a step. Each successful pulse earns 0.25 exactly once. The last pass ends the episode with WIN. The map number starts at 1. Cleared maps and spent actions count across the whole run. No reset.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 68 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
You have 38 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
