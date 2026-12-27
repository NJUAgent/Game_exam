# Wander · runway

Start at checkpoint 3. Activate the following crystals in order, 4 → 5 → 6 → 7. The game has already reached crystal 3 through normal play. You inherit the camera, momentum and hook charge at that point. The first command replaces the held keys.

## Scoring

The starting checkpoint earns no credit. Each of the 4 required crystals contributes 1/4 of the task score when touched in order. A contact before its turn needs to be repeated. Returning to a previous crystal earns no extra credit. Each step reward is the increase in this share. The task stops after the command that completes the sequence. Only a full share counts as success.

Falling sends you back to the game's most recent checkpoint. You keep your earned credit and can continue within the remaining budget. If you stop early or reach a budget limit, the earned fraction stands. These goals and limits are part of the exam. The original course allows continued play.

## View and input

Read the 640 × 360 first-person screenshot in `observation["image_png_base64"]`. Look for the floating crystals. The circle at the center is the reticle. The bar shows grappling energy. You can turn, walk, jump and grapple simultaneously. Momentum continues in the air.

Send one string `dx dy keys frames` with single spaces. Each accepted command uses one of your 240 decisions.

- `dx` and `dy` are integer mouse deltas from -2048 through 2048, applied once before movement. Positive x turns right. Positive y looks down. Use plain decimal integers without a plus sign or leading zeroes.
- `keys` is a nonempty subset of `wasdjg` in that order, or `-` to release all keys. The letters mean forward, left, backward, right, jump (Space) and grapple (Shift). Release jump before jumping again. Hold grapple to pull toward a surface, release to detach and recharge. A shot can miss or hit an obstacle.
- `frames` is a decimal integer from 1 through 60. The game advances this many ticks at 60 Hz and then waits for the next command. The wall clock continues while you plan.

For example, `12 -4 wj 8` makes a small right and upward adjustment and holds forward and jump for eight ticks. `0 0 - 1` releases all keys for one tick. You cannot reset.

## Client

Write and run a program using the public Python client. Check `steps_remaining` and `time_left_s`. Stop on `done`.

```python
from base64 import b64decode
from pathlib import Path
from game_client import GameClient

game = GameClient()
state = game.observe()
Path("/tmp/view.png").write_bytes(b64decode(state["observation"]["image_png_base64"]))
if not state["done"]:
    state = game.step("0 0 - 1", expected_step=state["step"])
```

Requests including JSON escaping must fit 4096 bytes. After a lost response, call `observe()` before sending another command.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
