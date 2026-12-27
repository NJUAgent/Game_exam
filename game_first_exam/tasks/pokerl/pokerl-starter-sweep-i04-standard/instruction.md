# PokeRL · PokeRL-StarterSweep

You control the protagonist in Pokemon Red (1996), running on the native PyBoy emulator through the pinned PokeRL environment. You start in the protagonist's bedroom. After each completed run the game resets to the same start save for the next run; the observation remains the game image only (no run counter), so your program must handle the three runs. The story validator reads the starter species and story flags from game memory for every run.

**Task.** This episode runs three consecutive story runs from the same bedroom save, each with a 3000-step budget. In every run obtain a starter, leave the house, visit Oak's lab and win the first rival battle; across the three runs use each of Bulbasaur, Charmander and Squirtle exactly once.

## Rules
- **Drive the game with a program.** Use the Python client to read the image observation and submit actions. Your program may run many steps in one execution.
- **No reset or undo.** You get one episode. Stop submitting actions when `done` is true.
- **One action = one native step.** Each accepted action advances the native PokeRL environment one step; the environment applies its own frame skip inside a step. Each run has a 3000-step budget; the episode's total budget is 9000 steps.
- **Multi-run exam.** This episode runs three consecutive story runs from the same bedroom save; each run has a 3000-step budget. After a run completes, the game resets to the same start save and the episode continues; the observation is the same game image only (no run counter). Your single program must detect the resets from the screen and must use each of Bulbasaur, Charmander and Squirtle once across the three runs. `done` becomes true only after the third run.
- The service records your live episode and grades it. Leave your main control script at `/app/output/gen.py` for the record.
- **Nothing is put into your context automatically.** Observations come back as a PNG in a Python dictionary. What you print, inspect and store is your code's decision.

## Scoring
You earn **100 points** if all three runs complete the story (starter, outside, lab, rival battle won) and the three runs use three distinct starters (all of Bulbasaur, Charmander, Squirtle). Any other outcome, including a step-budget timeout, earns **0 points**.

## Client (`/app/game_client.py`)
```python
from game_client import GameClient

game = GameClient()
spec = game.spec()                            # interface settings
print(spec["action_schema"]["enum"])          # the 7 button action names
print(spec["reset_budget"])                   # 0: no resets

obs = game.observe()                          # current snapshot without spending a step
print(obs["step"], obs["done"])               # accepted steps so far and whether the episode ended
if not obs["done"]:
    game.save_image(obs, "/app/output/frame.png")   # decode image_png_base64 to a PNG file
    print(obs["observation"]["image_width"], obs["observation"]["image_height"])

# Replace "up" with an action chosen from the frame.
# if not obs["done"]:
#     obs = game.step("up", expected_step=obs["step"])  # one native step
#     print(obs["step"], obs["done"])
```

### Observations
`observation` is the live game screen encoded as a PNG: `image_png_base64`, `image_width` and `image_height`. The frame shows the Game Boy screen downscaled to 80x72 pixels; use `game.save_image(obs, path)` to write the PNG and view it. Game state is image-only. The service also reports step and timing metadata. The Pokemon Red ROM and the frozen save states are the native ones; the observed screen is the only information about the game state.

### Actions and feedback
Each `step()` applies one action and returns the next snapshot with the same fields as `observe()` (`observation`, `step`, `done`, `steps_remaining`, `time_left_s`). `step` counts accepted steps across all runs; the native budget ends the episode at 9000. `done` becomes true only when the third run ends. The first two runs reset automatically on completion or step exhaustion. A missed objective in any run precludes success. `steps_remaining` is `None` because the service adds no cap beyond the native limit.

A non-idle action holds the button for six emulator ticks and releases it for 21 ticks before the four-tick native frame skip. `noop` applies only the native skip. Waiting costs wall time but no ticks. The upstream reward for the exam timing is logged separately for audit and does not determine completion points.

The 7 actions: `noop`, `up`, `down`, `left`, `right`, `a`, `b` (Start/Select are disabled by the native PokeRL environment). Pass the current `step` as `expected_step`. An unknown action or stale step raises `ValueError` without executing anything; call `observe()` before choosing your next move if a response was lost. A single `observe()` costs nothing; every accepted action advances the game.

## External material
You may install packages, read installed code, and use public tools and pretrained controllers. Note any external resources used. Do not look up or download a ready-made solution to this exact task, including reference solutions. Network access is open.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
