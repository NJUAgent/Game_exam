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

Each accepted `step(action, expected_step)` advances up to 200 ms of game time and returns one new frame. The fight pauses between calls. Pass the returned `step` as the next `expected_step`. After a stale step or a lost reply, call `observe()` before acting again.

## Actions

Use at most 256 characters per action. The service rejects strings outside `spec['action_schema']` without spending a step. A repeated head or an unknown head or label inside the allowed pattern spends a step as a no-op.

One action picks one option per head, in the text form `head=label; head=label`. Missing heads default to their option 0 (neutral), so `action=slash_101010` slashes without moving. The heads are:

- `move`: none, left, right, left_tap, right_tap
- `jump`: none, hold, press2_hold, tap1, tap2, tap3, tap4, tap5, tap6
- `action`: none, down_1..down_6, slash_101010, slash_010101, slash_100000, slash_010000, slash_001010, slash_000101, slash_000010, slash_000001, up_1..up_3, up_5, dash, dash_mid, heal

Check `spec['compact_actions']` for the exact head/option list; it is the authoritative table.

## Observation

Both `observe()` and `step()` return the native 854x480 RGB frame encoded as PNG in `reply['observation']['image_png_base64']`. No symbolic state, health bars as text, or privileged diagnostics are supplied. The player, the boss and the arena are what you see in the image.

## Scoring

The score is `round(1 - max(boss_hp, 0) / boss_max_hp, 4)` at the end of the fight. Only a native win sets `success`. Losses and timeouts keep damage credit. Equal scores tie.

## Limits

You have one episode and no resets. The game ends after at most 300 simulated seconds. The service also caps the run at 3600 actions. A native outcome on the last allowed step takes precedence. Stop when `done` is true.

A service time or step cutoff after at least one accepted action preserves partial damage. Ending the agent session while the fight is still active does not qualify for partial credit. No action file is required.

## External material
The network is open. You may install packages (pip, apt), and you may search for, download and use public tools, robot models and pretrained controllers: finding existing work and adapting it to this task is encouraged. Say in your notes what you used. You may read anything installed in your container, this benchmark's own source code included. The one thing not to look up is a ready-made solution to this exact task, such as this benchmark's reference solutions. This is an honour rule; trials are reviewed.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

The wall-clock budget includes service startup, planning, waiting and tool execution. At the cutoff, the live episode is sealed and graded as it stands. The client's `time_left_s` reports seconds left, capped by the session monitor's conservative deadline in `/run/rcb-limits/usage.json`. Harbor enforces the cutoff even if you have not called the client yet. Waiting counts too: a tool call that sends input to a process that keeps running (an interactive interpreter, a simulator loop, a server) can wait for the whole wait or yield time you give it even when the answer is printed at once, so give such calls a short wait and poll again if the output is not complete, or run one-shot scripts that exit when they are done. Installing packages is not cheating (`## External material` above).
