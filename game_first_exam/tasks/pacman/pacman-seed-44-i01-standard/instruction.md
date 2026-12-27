# Pac-Man · Native score

Maximize the native Pac-Man score in one game with seed 44. Collect pellets and avoid ghosts. Eat a power pellet to hunt vulnerable ghosts. You receive an RGB screenshot after each action. An action holds the chosen arrow key for up to ten 50 ms intervals. The game pauses between submissions. The wait action releases the keys while the game continues.

Every full 200 native points earns 10 percentage points, capped at 100. For example, 590 gives 20, 1000 gives 50 and 2000 gives 100. The exam stops at the first check with at least 2000 points even if native play could continue. Native game over or the limit of 240 actions also ends the run. The simulator records each change in native score as reward. Your earned bands survive game over and unfinished play. The final suite score is the arithmetic mean across seeds.

Use the live service through `/app/game_client.py`:

```python
from game_client import GameClient
game = GameClient()
print(game.spec())
obs = game.observe()
print(obs["observation"])
# obs = game.step("right", expected_step=obs["step"])
```

Actions: `up`, `down`, `left`, `right`, `wait`. The public response contains `step`, `done`, `steps_remaining`, and `time_left_s`; screenshots are returned as `image_png_base64`. Supply the current `expected_step` for each step. The client creates a request ID if omitted. On a lost response, retry with the same ID and payload, or observe before taking another step. Your output files do not determine the score.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools and pretrained controllers. Do not look up a ready-made solution to this exact task. Say in your notes what you used.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
