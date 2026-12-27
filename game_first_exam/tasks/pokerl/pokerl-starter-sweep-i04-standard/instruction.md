# PokeRL · PokeRL-StarterSweep

Complete three consecutive opening stories in Pokemon Red. Each run starts in the same upstairs bedroom. Leave home, visit Oak's lab, choose a starter and win your first rival battle with the starter alive. Use Bulbasaur, Charmander and Squirtle once each, in any order.

## Rules

- Use a Python program to observe the game and submit actions. One program execution can make many calls. Keep your main control script at `/app/output/gen.py`. The live episode determines your grade.
- You have one episode and at most 9000 accepted actions. You cannot reset or undo. Each run ends when the first rival battle ends or 3000 actions have been accepted in that run. The first two endings automatically load the starting save for the next run. The next observation shows the reset game. There is no separate run counter. The third ending closes the episode. A failed run or a repeated starter makes the overall score zero.
- You earn **100 points** for completing the entire objective, including on the last permitted action. Otherwise you earn **0 points**. The underlying training reward is recorded separately and does not affect these points.

## Client (`/app/game_client.py`)

```python
import base64
import zlib
from game_client import GameClient

game = GameClient()
spec = game.spec()
print(spec["action_schema"]["enum"], spec["max_steps"])
obs = game.observe()                         # read without spending a step
if not obs["done"]:
    game.save_image(obs, "/app/output/frame.png")
    encoded = obs["observation"]["stack_uint8_zlib_base64"]
    stack = zlib.decompress(base64.b64decode(encoded))
    assert len(stack) == 72 * 80 * 8
    # Example syntax for one button press
    # obs = game.step("up", expected_step=obs["step"])
```

### Observations

`observation` contains the upstream frame stack as compressed bytes. Decode it as shown above. The unsigned bytes are in row-major order with shape `(72, 80, 8)`. Each pixel holds four successive pairs of grayscale intensity and visited-area mask, oldest pair first. For row `y` and column `x`, the newest screen and mask are at offsets `8 * (80 * y + x) + 6` and `+ 7`. A mask value of 255 marks a visited area and 0 marks an unvisited area. The wrapper repeats the starting frame four times on reset.

`image_png_base64` is also available for the newest grayscale screen. Its dimensions are `image_width` 80 and `image_height` 72. The program receives these observations directly. Use your tools to inspect them as needed.

### Actions and feedback

Pass one of `noop`, `up`, `down`, `left`, `right`, `a`, `b` per `step()`. Start and Select are disabled. Each action advances one native step. A direction sends two one-tick taps separated by one released tick. A or B sends one one-tick tap. All actions include four more ticks after release, so directions cost seven emulator ticks, A and B five, and no-op four. Waiting uses wall time without advancing emulation.

`observe()` and `step()` return `observation`, the cumulative accepted `step`, `steps_remaining` in the episode, remaining wall time `time_left_s` in seconds and `done`. Stop when `done` becomes true, including at a native ending or budget cutoff. A stale step or invalid action raises `ValueError` without advancing the game. If a response is lost, call `observe()` before resuming.

## External material
You may install packages, read installed code, and use public tools and pretrained controllers. Note any external resources used. Do not look up or download a ready-made solution to this exact task, including reference solutions. Network access is open.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
