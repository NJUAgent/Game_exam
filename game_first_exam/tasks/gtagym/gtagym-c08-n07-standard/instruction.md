# GTAVBench · Single episode

Complete the mission shown in the upper left of the first 1280 × 720 screenshot. Save that frame before acting. Later frames show the current game view without the initial brief. Use the pictures, on-screen indicators and your action history to decide what to do.

## Client

Use the Python client in `/app/game_client.py` and keep your program under `/app/output/`. You can run scripts and inspect images there. This example saves the initial view. Choose your first action after reading it.

```python
import json
from game_client import GameClient

game = GameClient(startup_timeout=720, request_timeout=330)
spec = game.spec()
state = game.observe()
game.save_image(state, "/app/output/start.png")

def play(state, action):
    state = game.step(json.dumps(action), expected_step=state["step"])
    game.save_image(state, "/app/output/current.png")
    print(state["step"], state["steps_remaining"], state["time_left_s"],
          state["observation"]["accepted"], state["observation"]["outcome"])
    return state
```

Repeated reads do not move the game. Each call to `play` returns the new state. Pass it into the next call. Stop when `state["done"]` is true. The outcome is `active`, `success`, `failure` or `round_limit`. A session cannot be reset.

## Controls

Submit one JSON object on a single line. Use at most 3,500 characters. Each object needs a `keys` array, which may be empty. These are examples of independent inputs.

- `{"keys":[{"key":"w","duration_seconds":0.4},{"key":"a","duration_seconds":0.1}]}`
- `{"keys":[],"mouse":{"move":{"dx":42,"dy":-8}}}`
- `{"keys":[],"mouse":{"buttons":[{"button":"left","event":"down"}]}}`
- `{"keys":[],"wait_seconds":0.2}`

Keys start together and each lasts more than zero and at most one simulated second. The longest sets the turn duration. Repeat a key on the next turn to continue holding it. Use each key at most once. With empty keys, a mouse-only turn needs no wait. Use `wait_seconds` only with empty keys, in the same duration range.

A relative mouse move uses positive `dx` to the right and positive `dy` upward. Stay within ±640 horizontally and ±360 vertically. You may replace `move` with `"scroll":{"direction":"up","steps":2}` inside `mouse`. Use `up` or `down` and 1–6 steps. Include at most one `down` or `up` event per button (`left` or `right`). A held button stays down until released.

Use `w`, `a`, `s`, `d` to move. Turn with the mouse on foot and hold `Shift` to run. Use `f` to enter or exit a vehicle. When driving, use `w` for throttle, `s` to brake or reverse, `a` and `d` to steer and `Space` to brake. Other available keys are `Control`, `e`, `q`, `c`, `v`, `g`, `Numpad4`, `Numpad5`, `Numpad6` and `Numpad8`. Follow on-screen prompts for contextual actions.

In flight, `w` and `s` change throttle or lift. `a` and `d` control yaw. `Numpad5` pitches up and `Numpad8` pitches down. Bank with `Numpad4` and `Numpad6`. Toggle retractable gear with `g`. The mouse turns the view independently.

## Score and limits

You have one episode and up to 300 submissions. Only native success earns 100 points. Failure, an unfinished episode or running out of time or actions without success earns zero. The game can also end earlier under its own mission rules. Game time advances through actions while the real time budget continues during planning.

If the service rejects the request format, correct it before resubmitting. A response with `accepted` set to false uses one submission and keeps the current view. On a lost response, observe again to check your step before acting.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 10800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Native environment initialization finishes before the session monitor starts. The budget includes planning, tool execution and waiting after initialization. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` is capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
