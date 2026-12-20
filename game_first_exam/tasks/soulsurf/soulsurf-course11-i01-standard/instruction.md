# Soul Surf · course11

Clear level 11. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

Possess a free body with X from within one tile in each axis. Wait for the transfer before controlling the host. Move through every * token using hosts, then press D on E to advance. Losing a host frees the soul to seek another body. Several stages require changing bodies, operating switches or managing limited jumps.

Each action is a button code followed by a colon and a duration of 1 to 180 frames at 120 Hz, for example "RU:25". Supported codes are W (wait), L, R, U, D, LU, RU, LD, RD, X, XL and XR. Each command presses those keys anew, holds for the given frames and releases. In free flight use the four directions. The soul initially waits about 60 frames before moving. While bound, L and R run after a short acceleration delay, U jumps (or flips gravity for body type 4), D toggles a nearby switch or enters the exit, and X uses the host ability when available. Releasing X on a type 0 body can free another nearby body. Type 2 can double jump and type 3 can make multiple jumps. A fall or hazard can dislodge the soul.

Rows describe the 17 by 15 stage. The top left cell is (0,0) with positive right and down. Coordinates of tile centers are 16 times cell indices. A dot is air, # terrain, B a spring, * a token, E the exit, G a laser emitter, D a conditional block, ! a switch and ^ a hazard. Devices give [column,row,kind,group,flag,optional duration in seconds]. Kinds 6 and 7 mark emitters and conditional blocks, active when any switch of the same group is on, inverted for flag 1. Kind 8 is a switch, with flag 1 when on. Beams give [column,row,direction] with 1 vertical, 2 horizontal, 3 both.

Soul shows [x,y,vx,vy] in pixels and pixels per frame. While attached, follow the body at the host index instead. The host is -1 in free flight. Binding counts transfer frames left. Bodies have [x,y,vx,vy,type,available,controlled,gravity sign,jumps]. Frame counts simulated ticks. Other fields give level, levels, cleared, status, won and lost. Reward is 1 only when the exit activates. There are no retries.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 44 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("R:20", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 135 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
