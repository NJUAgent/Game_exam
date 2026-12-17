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
`observation` is the live game screen encoded as a PNG: `image_png_base64`, `image_width` and `image_height`. The frame shows the Game Boy screen downscaled to 80x72 pixels; use `game.save_image(obs, path)` to write the PNG and view it. The client exposes no numbers beyond the frame. The Pokemon Red ROM and the frozen save states are the native ones; the observed screen is the only information about the game state.

### Actions and feedback
Each `step()` applies one action and returns the next snapshot with the same fields as `observe()` (`observation`, `step`, `done`, `steps_remaining`, `time_left_s`). `step` counts accepted steps across all runs; the native budget ends the episode at 9000. `done` becomes true when the run objective is validated or the final run's budget is exhausted. `steps_remaining` is `None` because the service adds no cap beyond the native limit.

The 7 actions: `noop`, `up`, `down`, `left`, `right`, `a`, `b` (Start/Select are disabled by the native PokeRL environment). Pass the current `step` as `expected_step`. An unknown action or stale step raises `ValueError` without executing anything; call `observe()` before choosing your next move if a response was lost. A single `observe()` costs nothing; every accepted action advances the game.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
