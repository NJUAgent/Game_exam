# Runekeeper · sentinel

Draw on the original 800 × 1100 game canvas. The browser recognizes each stroke, including failed attempts. The native endless game counts defeated monsters. This Exam ends when you meet both targets or health falls below the required minimum. Death also ends play.

Reach score 11 or higher with at least 10 health remaining. Full completion scores 1. Any other outcome scores 0.

## Rules and controls

Use GameClient.save_image(state, "board.png") to check the six row and six column glyphs around the grid. Draw in the lower pad (y greater than 715). Start in the left half (x below 400) to select a row or the right half to select a column. Coordinates are pixels from the upper left.

Send a JSON string with two fields. The stroke is an ordered list of up to 96 integer [x,y] mouse positions within x = 0..799, y = 0..1099. The first point presses the mouse, subsequent points drag it and the last point releases it. Use an empty list to wait. Choose frames = 1..180 to run that many animation ticks at 60 Hz after release. Each request costs one decision. Check gesture for a recognized axis and index, "rejected" or null when no recognition event fires. A stroke while the stone is busy may have no effect. A wait of about 110 frames usually lets the animation finish.

The board is six by six. Each recognized symbol moves the stone along one axis. Staying put still costs a turn. A monster stops movement at contact. Passing over a rune triggers an effect centered at the end of the move or the contact cell. Used runes respawn. Monsters advance toward the left edge, damaging the base there. Each defeated monster adds one point. Health cannot recover. The run ends when you reach the goal or can no longer do so.

player is [x,y], with [0,0] at top left. enemies are [x,y,health,charge]. Monsters normally move at charge two. pickups are [x,y,element,pattern]. Elements 0,1,2 apply burning, freezing or immediate damage. Patterns 0 through 4 affect neighboring cells, a cross, diagonals, the row or the column respectively. The state also reports score and health. New waves become stronger as score rises.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 24 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
import json
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
game.save_image(state, "board.png")
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    action = json.dumps({"stroke": [[580, 820], [680, 960]], "frames": 110})
    state = game.step(action, expected_step=state["step"])
    print(state["step"], state["done"], state["observation"]["gesture"])
```

Actions can use up to 3072 characters. Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 36 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
