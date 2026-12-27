# Backorder Storehouse · nightshift

Complete all 36 orders in sequence on level 9 with a final score of at least 720. This task starts at the beginning of the level after the five-second countdown. Its parcel seed is 460.

## Playing the game

You see the original desktop game in an 800 × 500 RGB screenshot. The queue across the top shows upcoming orders. Match the first outstanding airport code and number to a parcel. Drag to look around the racks and use movement keys to get closer. Click the parcel, then click the loading dock for its country. Germany is red, France is blue, and Italy is green. You have one hand. Click a held parcel's original slot to put it back.

The release can initially show a red “Bad country” banner and yellow “RGB 123” placeholders. You start empty-handed on zero points. Check the native score and order queue to confirm a delivery.

## Actions

Send one lowercase string per step. Pixel coordinates start at the top-left corner. Valid x values run from 0 through 799 and y values from 0 through 499.

- `drag x1 y1 x2 y2` holds the left mouse button while moving between two pixels. Drag right to turn right and drag up to look up.
- `click x y` clicks at that pixel. The game's raycaster determines the target.
- `walk w`, `walk a`, `walk s` and `walk d` move forward, left, back and right. Diagonal inputs are `walk wa`, `walk wd`, `walk sa` and `walk sd`. Movement has inertia.
- `wait` lets time pass without input.

## Scoring and timing

The game gives 20 points per correct delivery. Attempting to ship a held parcel out of order or to the wrong country costs 10 points. A rejected parcel stays in hand. The level ends when all parcels ship or when the native 120-second timer expires.

Every action advances the browser clock by 64 ms. A click lands 32 ms into its step. The final delivery stops the timer immediately. The browser waits between actions. You have at most 1,875 actions and cannot reset. Wall-clock time continues while you plan. Finishing every order with at least 720 points earns 1 for this task. All other outcomes earn 0.

## Client

Write and run a program using the public Python client. Stop when `done` is true. Check `steps_remaining` and `time_left_s` before submitting another action.

```python
from base64 import b64decode
from pathlib import Path
from game_client import GameClient

game = GameClient()
state = game.observe()
Path("/app/output/view.png").write_bytes(b64decode(state["observation"]["image_png_base64"]))
if not state["done"]:
    state = game.step("drag 20 10 200 10", expected_step=state["step"])
```

If a response is lost, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
