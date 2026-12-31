# Science Birds Novelty / Medium

Clear all pigs in one competition level. Use the Python client to inspect the scene and launch the birds on the sling. The level may change the usual behavior of a bird or object.

## Rules
- Play one episode with no resets. Your program can make multiple calls. Stop when `done` is true or after eight commands. The game can end earlier on a win or loss. The command limit does not tell you how many birds are available.
- A win earns 100 points. Otherwise you earn up to 40 points, increasing linearly from 0 at zero native points to 40 at 10,000 native points.
- The service grades live play. No file submission is required. Allow time for the game to process each shot within the wall-clock limit.

## Client
```python
from game_client import GameClient

game = GameClient(startup_timeout=120, request_timeout=75)
obs = game.observe()  # No action consumed.
print(obs["step"], obs["steps_remaining"], obs["time_left_s"], obs["done"])
if not obs["done"]:
    game.save_image(obs, "/app/output/view.png")

# Syntax only. Choose integer x, y and tap_ms from the observation.
# if not obs["done"]:
#     obs = game.step(f"{x} {y} {tap_ms}", expected_step=obs["step"])
#     print(obs["done"], obs["observation"]["native_level_score"])
#     game.save_image(obs, "/app/output/after.png")
```

## Controls
Send three space-separated integers `x y tap_ms`.

- `x y` is the point where you release the pulled-back bird. Use the original 640 × 480 screenshot, with the origin at the top left, x increasing rightward (0–639) and y downward (0–479). A correctly formatted command outside the image spends one action without firing.
- The bird normally launches in the opposite direction to the pull from the sling. Pulling farther increases launch strength up to the sling's limit.
- `tap_ms` is a delay in milliseconds after release. Use 0 for no tap. The interface accepts 0–9999 and the game caps the delay at 5000. A tap can activate a bird's power once while it is in flight.
- For ordinary birds, blue splits, yellow speeds up, black explodes and white drops an egg. An ordinary red bird has no tap power.

## Observations and feedback
`observe()` and `step()` each return one snapshot to your program. Inspect the saved PNG with your tools. The `observation` dictionary also contains `native_state` (`PLAYING`, `WON` or `LOST`), `native_level_score` and `shots` (accepted commands). Use the returned `step` for the next call. If a response is lost, call `observe()` to check the step and scene before acting again.

## External material
The network is open. You may install packages and use public tools or general game-playing methods. Say in your notes what you used. Do not look up a ready-made solution, seed, map or action sequence for this exact task, including reference solutions. Obtain the game state only through the documented service endpoints.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
