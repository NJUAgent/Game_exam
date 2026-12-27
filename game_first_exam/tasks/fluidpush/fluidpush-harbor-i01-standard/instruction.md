# Push Back · harbor

Clear native board 10 by guiding green particles to the exit.

## Rules and controls

Your program steers the current by dragging a pointer. The first observation follows four frames without input. Each decision advances four more frames. You get coordinates instead of a browser image and choose one straight drag at a time. Send the string `x,y,dx,dy` with integer start coordinates from -99 through 355 and integer displacement per frame from -99 through 99, without spaces. The four pointer positions are (x+i*dx,y+i*dy) for i in 0..3. The pointer can start or travel off-screen. A zero displacement has the same effect as waiting. Send `wait` to let the flow evolve without dragging. Motion persists and can carry samples past the target.

The playfield is 256 by 256, origin at the lower left, x right and y up. `pixels` lists the green samples, `count` their number and `center` their rounded centroid. `goal` is the exit centre. `gap` is the rounded distance from the closest sample to the exit. It is only a guide. `terrain` is a coarse 64 by 64 map, row zero at the bottom, # for a wall and . for open space. Cell (i,j) covers x from 4i to 4i+3 and y from 4j to 4j+3. `objects` lists visible red, yellow, blue and purple sample positions by colour where present. Red can remove green, green can convert yellow and yellow can change blue. Colours and flow evolve as you play.

The game checks contact every four frames. At least one green sample's 2 by 2 cell centre must fall strictly within 8.96 pixels of the exit. The game ends on contact or when all green samples disappear. Your score is 1 only for a native win and 0 otherwise. The observation shows `status` as `PLAY`, `WIN` or `LOSS`. Running out of time or decisions without winning earns 0, even if `status` is still `PLAY`.

## Client

Write and run a program using the public Python client. The game waits between calls. Each accepted request advances one decision. You have 420 decisions and cannot reset. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()
state = game.observe()
print(spec["action_schema"], state["observation"])
# Syntax example only. Use the latest step number for each action.
if not state["done"]:
    state = game.step("64,64,5,5", expected_step=state["step"])
    print(state["step"], state["done"], state["observation"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 360 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
