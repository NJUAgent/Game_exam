# Procgen · CoinRun

You control a character in a side-scrolling platform game. Collect the coin while avoiding lethal obstacles and enemies. Use the Python client to inspect images and select actions.

## Observing and timing

You decide when to inspect the game. Each `step()` returns a frame with its result. Call `observe()` whenever you want to read the current frame without advancing the game. Your program can process every frame returned by `step()` and choose actions in a loop.

Every accepted `step()` advances your only scored episode, including `NOOP` and actions taken during debugging. The episode cannot be reset or undone.

Your **600-second wall-clock limit** starts when the exam session starts. Writing code, debugging, inspecting frames, waiting, and running your program all count. For the session deadline, check `time_left_s` or `deadline_utc` in `/run/rcb-limits/usage.json`.

## Rules

- Drive the character with a program. Your program may execute multiple client calls in a loop.
- You get one episode. Stop submitting actions when done is true.
- Use the images and interface feedback returned by the client.
- Each accepted action advances one native step. Waiting or reading an observation keeps the same game state while the wall-clock timer continues.
- The live episode determines the score. Leave the main control script at /app/output/gen.py for the record.
- Images are returned to your program. Save or inspect them through your tools as needed.

## Scoring

You earn 100 points when the native game registers collection of the coin. An episode that finishes without completion earns 0 points.

## Client

```python
import base64
from pathlib import Path
from game_client import GameClient

game = GameClient()
spec = game.spec()
print(spec['action_schema']['enum'])
obs = game.observe()  # reads the current snapshot without spending an action
print(obs['step'], obs['done'], obs['time_left_s'])
Path('/app/output').mkdir(parents=True, exist_ok=True)
Path('/app/output/frame.png').write_bytes(
    base64.b64decode(obs['observation']['image_png_base64']))

# Syntax example. Choose an action using the current observation.
# if not obs['done']:
#     obs = game.step('NOOP', expected_step=obs['step'])
```

### Observations

image_png_base64 encodes the native 64×64 RGB image as a PNG. Image columns increase rightward and rows increase downward. You may retain previous frames in your program.

At the episode boundary, the final snapshot retains the last image from before the ending action. Check done before choosing another action.

### Actions and feedback

The enum strings follow the native 15-action order shown below.

```text
LEFT_DOWN, LEFT, LEFT_UP, DOWN, NOOP, UP,
RIGHT_DOWN, RIGHT, RIGHT_UP, D, A, W, S, Q, E
```

UP is jump, and LEFT_UP and RIGHT_UP combine horizontal movement with jump. The remaining letter buttons retain the native game's behavior. NOOP supplies no button input while advancing a step.

step() returns the updated observation, step, done, steps_remaining and time_left_s. steps_remaining is None because the service adds no public action cap. The native episode ends after at most 1000 actions. The configured wall-clock limit also applies. done can indicate success or failure.

Pass the current step as expected_step. An unknown action or stale step raises ValueError without executing an action. If a response is lost, call observe() to confirm progress before choosing the next action.

## External material
The network is open. You may install packages and use public tools or general game-playing methods. Say in your notes what you used. Do not look up a ready-made solution, seed, map or action sequence for this exact task, including reference solutions. Obtain the game state only through the documented service endpoints.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
