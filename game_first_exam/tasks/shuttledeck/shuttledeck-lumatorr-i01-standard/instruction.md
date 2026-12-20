# SHUTTLEDECK · lumatorr

Complete flight 12 with at least 16 minerals and at least 2 shield remaining. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

Each action advances half a second. Choose wait, first, second or third to wait or tap the corresponding hand slot. Your initial cards take one action to appear. Rho targets the upper lane (0), Gamma the middle (1), Beta the lower (2). Every play costs one energy, including selecting your current lane. Empty slots or insufficient energy act as wait. Energy regenerates at 0.75 per second to a maximum of five. Cards refill automatically from a shuffled deck of three copies of each. You cannot buy upgrades mid-flight.

The observation shows hand, energy, shield, minerals, target lane, actual lane, ship [x,y], collision scale and objects as [rock or ore,x,y] in an 800 by 480 view, x right and y down. Objects approach from the right, roughly 189 pixels per action. Lane centers are 86.4, 163.2 and 240. Motion eases toward the selected lane. Each rock hit costs one shield. Ore awards 1, 3 or 7 minerals on contact. Zero shield ends the run. tick is flight progress after takeoff. Scene 2 means flying, 4 means destroyed, 3 and 5 indicate arrival.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 45 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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
You have 33 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
