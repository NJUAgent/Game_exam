# The Incredible Machine · Complete Puzzle 1 and Puzzle 2 in sequence

Complete two puzzles in one session. Each of the following checkpoints earns one quarter of the score, in order.

1. Get the basketball through the hoop in Puzzle 1. Leave the completion dialog visible for an observation.
2. Continue to the next puzzle using Advance. Open the full-size Mirror Images workshop with both blue bowling balls still on their starting conveyors.
3. Run the second machine so that both blue balls are inside the two metal baskets at the same time, one in each.
4. Reach the Puzzle 2 completion dialog. Leave it visible for an observation. A frame showing the dialog and both balls in their baskets can earn the last two checkpoints together.

You start in the full-size workshop of Puzzle 1. Select a part in the right tray and click to place it. For a belt, select the belt and click two compatible hubs. Select a placed part to see its controls. Click the landscape control at the top right to run the machine. A right click can return to the control panel. Use the green play button to enter the workshop. The emulator can take time to switch screens. Check the frame before proceeding.

Drive the game with a program in `/app/output/gen.py`. Read frames and issue actions through the client. Frames are returned to the program. Inspect them as needed.

## Client

```python
from game_client import GameClient

client = GameClient(startup_timeout=180, request_timeout=45)
spec = client.spec()
obs = client.observe()
client.save_image(obs, '/app/output/view.png')
if not obs['done']:
    obs = client.step('wait 0.1', expected_step=obs['step'])
    print(obs['step'], obs['done'])
```

Use the returned step number for the next request. If a response is lost, call `observe()` to check the current step before acting again. Stop when `done` is true.

## Observation and actions

The observation field `image_png_base64` contains a PNG of the 640×400 RGB game canvas. The visible play area occupies rows 0 to 374. Lower y coordinates outside this range are clamped.

Each action takes one step. The game pauses between actions. Each step advances the emulator for the chosen action plus a 0.4 s observation window. Long waits count against wall time.

- `move x,y` moves the pointer in the game area. Coordinates start at the top left. Use x from 0 to 639 and y from 0 to 399.
- `click` clicks at the current pointer. Supported options include `click right` and `click shift+ctrl`.
- `drag x,y` drags from the current pointer.
- `scroll_up n` and `scroll_down n` scroll the wheel.
- `write text` types text.
- `press_key Enter` presses a key. `hold_key ArrowUp,2` holds for two seconds. The default is 0.5 s.
- `wait seconds` advances the game without input.

## Scoring

The 4 checkpoints above are evaluated from the visible frame after each action. Progress is the fraction reached in order. Full credit and `won` require all checkpoints. No action file is needed.

## Limits

One episode with no resets and at most 400 actions. The score is sealed when the agent exits or the time limit is reached.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
