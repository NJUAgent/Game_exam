# Procgen · CoinRun — Successive obstacles

You control a character in a side-scrolling platform game. The route includes successive obstacles.

**Task.** Use the Python client to inspect the game frames, choose movement and jump actions, and collect the coin.

## Observing and timing

You decide when to inspect the game. Each `step()` returns a frame with its result. Call `observe()` whenever you want to read the current frame without advancing the game. Your program can process every frame returned by `step()` and choose actions in a loop.

Every accepted `step()` advances your only scored episode, including `NOOP` and actions taken during debugging. The episode cannot be reset or undone.

Your **600-second wall-clock limit** starts when the exam session starts. Writing code, debugging, inspecting frames, waiting, and running your program all count. For the session deadline, check `time_left_s` or `deadline_utc` in `/run/rcb-limits/usage.json`.

## Rules

- **Control the character with a program.** Your program may read frames and act in a loop.
- **One episode.** Stop submitting actions when `done` is true. Reset and undo are unavailable.
- **Use the public observation.** Inspect the image and the feedback returned by the client. Images are returned to your program for you to save and inspect.
- **Action limit.** Each accepted action advances one native frame, including `NOOP`. The native episode ends after at most 1000 actions. The separate wall-clock budget is in **Time limit** below.
- Leave your main control script at `/app/output/gen.py`. Your score comes from the live episode.

## Scoring

Collecting the coin scores **100 points**. An episode that ends without collecting it scores **0 points**.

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

### Observations

`observation["image_png_base64"]` contains one native 64×64 RGB frame encoded as PNG. Image columns increase to the right and rows increase down. You may retain previous frames. At native episode end, the returned image can be the frame immediately before the ending action.

### Actions and feedback

Use the 15 action names returned by `spec()`. `LEFT` and `RIGHT` move horizontally. `UP` jumps, and `LEFT_UP` and `RIGHT_UP` combine movement and jump. `NOOP` applies no button input while advancing the game. Reading a frame or waiting between requests spends no game actions and still uses wall-clock time.

`step()` returns the same fields as `observe()`: `observation`, `step`, `done`, `steps_remaining`, and `time_left_s`. `steps_remaining` is `None`; the native 1000-action limit still applies. `done` can indicate success or failure.

Pass the most recently observed `step` as `expected_step`. An unknown action or stale step raises `ValueError` without executing an action. If the response is lost, call `observe()` to check whether the game advanced before choosing another action.

## External material
The network is open. You may install packages and use public tools or general game-playing methods. Say in your notes what you used. Do not look up a ready-made solution, seed, map or action sequence for this exact task, including reference solutions. Obtain the game state only through the documented service endpoints.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
