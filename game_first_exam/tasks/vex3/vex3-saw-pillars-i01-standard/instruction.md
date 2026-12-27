# Vex 3 · Act 5

Ascend the three pillars beyond the spawn in Act 5.

Make three grounded landings on successive pillars. Land at x from 864 to 964 near y = 240 for 20 points. Land at x from 1064 to 1164 near y = 190 for 30. Land at x from 1264 to 1364 near y = 140 with flag 1 active for 50. Coordinates are in world pixels with y increasing downward. “Near” means less than 1 pixel away. Grounded means a standing, running or sliding ground state with zero vertical velocity.

Reach milestones in order. Each pays once. The challenge ends at the last milestone, the native exit, the first death or the 1,500-action limit. Earlier points are kept. Score and accumulated reward equal the points earned divided by 100. Success requires all milestones. The benchmark averages the five scores equally.

The game uses its native 30 Hz physics clock. The simulator waits for local assets to load before advancing the browser clock. After the character lands at spawn, play pauses between actions.

Read the RGB screenshot to time each move. Choose `wait` (no keys), `left`, `right`, `down`, `jump` (up), `jump_left`, `jump_right` or `slide` (right + down). These commands hold the arrow keys for up to 64 ms. Prefix any command with `tap_` for one 16 ms interval, including `tap_wait` to advance without pressing keys. Each submission costs one action. The simulator checks milestones and stopping conditions every 16 ms and releases the keys when the move or episode ends. A single short tap may end before the next physics update. World coordinates and native checkpoint records are private to the verifier.

Write and run a Python controller in the agent workspace. Use the live service through `/app/game_client.py`.

```python
from game_client import GameClient
game = GameClient()
print(game.spec())
obs = game.observe()
game.save_image(obs, "frame.png")
# obs = game.step(action, expected_step=obs["step"])
```

Read `step`, `done`, `steps_remaining` and `time_left_s` from the reply and the PNG from `obs["observation"]["image_png_base64"]`. Stop when `done` is true. The client submits one action with the current step and generates a request ID unless supplied. To retry a lost reply, reuse the same ID and payload. No reset is available. The verifier reads simulator records, not agent files.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
