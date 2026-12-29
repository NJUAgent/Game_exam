# Seaquest · Expert dive

Control a submarine, shoot enemies and pick up divers. Watch the oxygen gauge and surface to refill it. Surfacing with six divers earns a rescue bonus. Surfacing with one to five divers costs one diver. Surfacing empty after a dive costs a submarine.

**Task.** Earn at least **1100 new points from the playable start** in one episode. Start in later waters with a nearly empty oxygen gauge. Reach the surface and refill before losing a submarine, then continue scoring. The game starts from a fixed active position. The score displayed by the game includes points from before your turn. Those points do not count toward your task.

## Rules

- Write a self-contained Python controller (1 byte to 1 MiB). Run `python /app/submit.py controller.py` to submit one version. Wait for the episode result and controller log tail before revising or submitting again.
- Up to three submissions share the wall-clock budget below. Each version starts from the same frozen position. The controller runs separately as an unprivileged process, with a read-only root, 1 CPU, 1 GiB memory, 64 processes/threads including its runner, and 64 MiB of scratch space in `/tmp`. Only the final 4096 bytes of its output return to the author.
- The task caps each episode at 3,000 actions with no resets (the emulator has a separate 108,000-frame limit). Stop submitting actions when `done` is true. A script that exits ends its attempt, and a script that fails to start still uses an attempt.
- Each episode's score is 100 times cumulative native reward divided by 1100, clipped to [0, 100]. Your score stays at 0 until the first full refill. You must complete it before losing a submarine. The session score is the highest verified episode score. If you submit nothing, your score is zero.

## Client used inside the submitted controller

```python
from game_client import GameClient

game = GameClient()
spec = game.spec()                          # Read legal actions and limits
obs = game.observe()                        # Read the current snapshot without an action
game.save_image(obs, "/tmp/view.png")  # Save a frame inside the controller container
print(obs["step"], obs["observation"]["native_return"])
if not obs["done"]:
    # Syntax example. Choose the action based on your observations.
    obs = game.step("NOOP", expected_step=obs["step"])
```

### Observations

`observation["image_png_base64"]` contains one 160×210 RGB PNG from the emulator. Your program can decode it or save it with `game.save_image()`. NumPy and Pillow are available. Use `/tmp` for scratch files. `lives` is the native lives count, `reward` is the latest action's native point change and `native_return` is the cumulative reward from your actions. Both score fields start at zero. `refill_completed` indicates whether you completed the required refill before losing a submarine.

### Actions and feedback

`NOOP`, `FIRE`, and the eight directions. An action such as `DOWNLEFTFIRE` combines movement and fire. Use the exact names in `spec()['action_schema']['enum']`.

Each accepted action advances up to four emulator frames and returns the latest snapshot. The emulator may repeat the previous input with 25% probability per frame. Waiting and observing do not advance the game.

`step` counts accepted actions. `steps_remaining` counts the actions left and `time_left_s` gives the shared seconds remaining for this attempt. `done` indicates a native ending or an exhausted budget. You can finish an attempt at the target by exiting your program. If an action response is lost or the step number is stale, call `observe()` before choosing the next action.

## External material
Use only the materials already available in your container. Do not search for or download solutions, demonstrations, or policies. Only the harness may use its configured model API.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator (`sim`) and `worker1`, `worker2` and `worker3` run in containers of their own and do not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1200 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Writing, revising, waiting and running all three submissions share one wall-clock budget. Use `/run/rcb-limits/usage.json` in the authoring container for a conservative session deadline. In a controller, `time_left_s` counts the remaining shared time from the start of the attempt, including emulator initialization. At cutoff the current episode is scored as it stands; earlier verified scores still count.
