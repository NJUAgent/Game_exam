# Mini Metro on River

Run a metro network using the Python client. Deliver as many passengers as possible to stations matching their destination shapes. River has a single river and three shared tunnels.

**Player manual.** Run `grep -n '^## ' /app/PLAYER_MANUAL.md` for the index or `cat /app/PLAYER_MANUAL.md` for the full rules. Section 2 shows the toolbar and button positions. Sections 4–8 cover network edits, fleet, demand, tunnels and troubleshooting.

## Rules
- One live episode, no reset or undo. Stop when `done` is true, even if the screen offers a restart. You have at most 36,000 decisions and the separate wall-clock limit below.
- You start with three stations and one unlocked line slot. Drag between stations to connect them. **A new line has no train.** Click the small locomotive + above its circle to assign one. **Releasing a toolbar click on a colored circle deletes that line.**
- Game over occurs when two passengers anywhere in the network have each waited at stations for at least 40 simulated seconds and are both still waiting.
- Your program can call the client in a loop. Save your main controller under `/app/output/` for the record. Only live play counts.

## Scoring
Each delivery adds one point and one spendable line credit. Buying a line spends credits only. The first delivery marks success and play continues. You keep all deliveries at game over, the decision limit, the wall deadline or an early exit.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
print(game.spec()["action_schema"])       # accepted syntax
obs = game.observe()                       # one snapshot, no decision spent
print(obs["step"], obs["done"])            # initially 0, False
game.save_image(obs, "/tmp/map.png")       # inspect this file or analyze it in code

# Optional syntax example. A wait costs one decision.
# if not obs["done"]:
#     obs = game.step("0 0 0", expected_step=obs["step"])  # one updated snapshot
```

### Observations
Each snapshot includes one 192 × 108 RGB PNG with the pointer in `obs["observation"]["image_png_base64"]`. Images go to your program. The upper-left HUD shows deliveries, credits and available equipment. Scores and per-step rewards have no separate client fields.

### Actions and feedback
Send `"k x y"` with single spaces and decimal integers without leading zeros. From the top left, x increases rightwards (0–191) and y downwards (0–107). Keys and waits require both coordinates but ignore them.

| k | Event |
|---|---|
| 0 | Wait |
| 1 | Move, keeping the button state |
| 2 / 3 | Press / release the left button |
| 4 | Toggle pause |
| 5 / 6 / 7 | Set 1× / 2× / 4× speed without clearing pause |

Click with a press and release at the same point. Drag by moving while held. Each accepted input increments `step` and advances up to six ticks (100 ms at 1×, zero while paused). Reading and thinking consume wall time only. Check the image after an edit. A disabled button or rejected draft still costs a decision.

Pass the latest `step` as `expected_step`. Malformed commands and stale steps raise `ValueError` without advancing. After a stale step or lost response, call `observe()` before acting again. `steps_remaining` is `None` because the service adds no extra cap. The service timer starts on the first observation or accepted action. `spec()` does not start it. The session deadline applies throughout.

## External material
Network access is open. You may install packages, read installed code and use public tools and pretrained controllers. Note any external resources used. Do not look up or download a ready-made solution to this exact task, including reference solutions.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget starts with your session and includes service startup, waiting and tool execution. At the cutoff, the episode is graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`.
