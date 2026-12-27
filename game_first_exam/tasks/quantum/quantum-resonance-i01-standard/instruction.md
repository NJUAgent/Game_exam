# Quantum Game with Photons · resonance

Resolve dense splitter networks and a first coupled interferometer. Each of four boards earns 0.25 when solved. Progress survives the decision or time limit. The task ends on the fourth pass.

## Board and inventory

Each of the four boards is a new puzzle using the original game optics. You see the current board only. Coordinates are zero-based, with x increasing right and y down. Read a cell as `grid[y][x]`. A dot is empty. The source arrow `> ^ < v` shows its direction. D marks an omnidirectional detector and X marks a mine. The initial layout in `fixed` marks permanent elements. Every dot in that layout can hold one movable component.

Use `stock` to check the remaining count of each component. All placements start at rotation zero. Each action costs one decision. Use lowercase words and single spaces. Each coordinate is a one- or two-digit integer with an optional minus sign.

- `place mirror 2 3` drags one mirror from stock to an empty cell. Replace `mirror` with `splitter` or `glass` as needed.
- `rotate 2 3` clicks a movable component. Mirrors cycle through horizontal `=`, slash `/`, vertical `|` and backslash `\`. Splitters cycle through horizontal `~`, slash `+`, vertical `:` and backslash `-`. A glass slab `g` has one setting.
- `move 2 3 4 5` drags a component to the new cell without changing its rotation. Dropping on itself rotates it. Dropping outside the board returns it to stock.
- `return 2 3` returns a component to stock. A later placement starts at rotation zero.
- `fire` evaluates the board. Empty stock, frozen or missing pieces and occupied destinations leave the layout unchanged.

## Light and scoring

A unit-amplitude pulse travels one cell per simulation tick. A mirror reflects across its line and multiplies amplitude by -1. For a beam parallel to the mirror the original tensor has no reflected output. A splitter transmits straight with factor 1/sqrt(2) and contributes i/sqrt(2) along the reflected path when it exists. Glass multiplies amplitude by i. Add simultaneous amplitudes in the same cell and outgoing direction before squaring their magnitude. Detectors, mines, the source and edges absorb incoming light. The simulation keeps components with intensity above 0.00001 and runs for at most 1000 ticks per pulse.

Each detector must absorb more than 0.01 probability, their total must exceed 0.99, and mines together must absorb less than 0.01. The `reading` gives detector hits (i=x, j=y, probability), forbidden probability, traced segments [x1,y1,x2,y2] and the win flag. A miss allows another attempt. Editing clears the reading. On success the solved board stays visible with status NEXT. Use `fire` again to advance and receive the new board's stock. Other actions in NEXT cost one decision without effect. The fourth pass ends the episode with WIN. The score is the number of cleared boards divided by four, including partial progress at a limit.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 105 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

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

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
