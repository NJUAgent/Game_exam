# GameDojo · Hollow Knight · Needle Warden

Defeat the Needle Warden boss in a Hollow Knight fan remake. You control the Knight from raw RGB frames. The episode ends when the boss dies (win), the Knight dies (loss) or the native time budget runs out (timeout). Your score is `boss_damage`, the fraction of boss HP removed. For example, 65% damage earns 0.65 even if you lose. A win is recorded separately.

This encounter uses the easy difficulty setting.

**Drive the character with a program.** Write your controller in `/app/output/gen.py`, inspect the returned images, and issue actions. Nothing is put into your context automatically.

## Client (`/app/game_client.py`)

```python
from game_client import GameClient

client = GameClient()
spec = client.spec()                        # action grammar and the compact action table
print(spec['compact_actions'])              # every head and its option labels
obs = client.observe()                      # {'step': 0, 'done': False, 'observation': {...}}
client.save_image(obs, '/app/output/view.png')  # save the native 854x480 RGB image for inspection

if not obs['done']:
    reply = client.step('move=right; action=slash_101010', expected_step=obs['step'])
    print(reply['step'], reply['done'])
```

`step(action, expected_step)` is synchronous: the simulator advances one 200 ms action packet and returns the new observation. Reuse `reply['step']` as the next `expected_step`. A stale `expected_step` rejects the request; observe before acting.

## Actions

One action picks one option per head, in the text form `head=label; head=label`. Missing heads default to their option 0 (neutral), so `action=slash_101010` slashes without moving. The heads are:

- `move`: none, left, right, left_tap, right_tap
- `jump`: none, hold, press2_hold, tap1, tap2, tap3, tap4, tap5, tap6
- `action`: none, down_1..down_6, slash_101010, slash_010101, slash_100000, slash_010000, slash_001010, slash_000101, slash_000010, slash_000001, up_1..up_3, up_5, dash, dash_mid, heal

Check `spec['compact_actions']` for the exact head/option list; it is the authoritative table.

## Observation

`observe()` returns `image_png_base64`, the native 854x480 RGB frame encoded as PNG. No symbolic state, health bars as text, or privileged diagnostics are supplied. The player, the boss and the arena are what you see in the image.

## Scoring

`success` is the native `win` outcome: the boss is defeated. The reported metrics are `win` (0/1), `boss_damage` (fraction of boss HP removed, 0..1), `outcome` (win/loss/timeout), `seconds` and `player_hp`. A timeout that damaged the boss counts as a loss, not a success.

## Limits

You have one episode and no resets. The native time budget (300 simulated seconds) or the Knight's death ends the episode. Exiting your agent session or reaching the wall-clock cutoff seals the live result. Submit no further actions once `done` is true. No action file is required for grading.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is wall-clock time from the start of your session; the time you wait for the simulator service counts. When it is up you are stopped without warning and the episode is graded as it stands at that moment. The service's `time_left_s` counts the same limit from your first request to the service, so it never runs out before your time does: your real time left is `time_left_s` minus the time you spent before that request. Plan by it. Your session started when you received this task. `/run/rcb-limits/usage.json`, rewritten every few seconds, gives the time left on this limit (`time_left_s`) and its end (`deadline_utc`), counted from a little before your session started, so it never gives you more time than you have: read it (or run `date`) before you decide that time is short, never guess. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
