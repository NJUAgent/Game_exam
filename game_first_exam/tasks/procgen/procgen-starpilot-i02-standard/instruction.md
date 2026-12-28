# Procgen · Starpilot

**Task.** Pilot your ship through the scrolling level, dodging obstacles and enemy fire.


This exam uses a native hard-distribution level. A successful run must complete the level.

## Observing and timing

You decide when to inspect the game. Each `step()` returns a frame with its result. Call `observe()` whenever you want to read the current frame without advancing the game. Your program can process every frame returned by `step()` and choose actions in a loop.

Every accepted `step()` advances your only scored episode, including `NOOP` and actions taken during debugging. The episode cannot be reset or undone.

Your **600-second wall-clock limit** starts when the exam session starts. Writing code, debugging, inspecting frames, waiting, and running your program all count. For the session deadline, check `time_left_s` or `deadline_utc` in `/run/rcb-limits/usage.json`.

## Rules

- Use the public GameClient to control a single episode. Reset and undo are unavailable.
- Each accepted action advances one frame, up to 1,000 actions. Stop when `done` is true.
- Your score is the total native game reward. Native level completion is recorded separately.
- Leave your main control script at `/app/output/gen.py`.

## Client (`/app/game_client.py`)

```python
from pathlib import Path
from game_client import GameClient

game = GameClient()
spec = game.spec()                            # public action schema and reset budget
print(spec["action_schema"]["enum"])
obs = game.observe()                          # read the current frame without acting
print(obs["step"], obs["done"], obs["time_left_s"])
if not obs["done"]:
    out = Path("/app/output")
    out.mkdir(parents=True, exist_ok=True)
    game.save_image(obs, out / "frame.png")    # open the saved image with a viewing tool

# Syntax example only. Choose the action from your observation.
# if not obs["done"]:
#     obs = game.step("NOOP", expected_step=obs["step"])
#     print(obs["step"], obs["done"])
```

### Observations and actions

The observation contains a native 64×64 RGB PNG. `observe()` reads the image without stepping. The frame returned at a native episode boundary is the last pre-action image. Your program may read frames in a loop. Save and open a frame with the image viewer when you need to inspect it directly.

The action names from `spec()` are Procgen's native controls. Directional inputs include diagonals. `NOOP` advances the game with no button input. `D`, `A`, `W`, `S`, `Q` and `E` are game-specific buttons that may have no effect. Pass the latest observed `step` as `expected_step`.

## External material
The network is open. You may install packages and use public tools or general game-playing methods. Say in your notes what you used. Do not look up a ready-made solution, seed, map or action sequence for this exact task, including reference solutions. Obtain the game state only through the documented service endpoints.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
