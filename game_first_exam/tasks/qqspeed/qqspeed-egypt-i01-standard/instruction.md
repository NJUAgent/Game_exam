# QQSpeed · Pharaoh

You control the red car on Pharaoh Pyramid in a six-car race against five AI opponents.

**Task.** Use the Python client to practice and submit a key sequence or JavaScript driver. Finish both laps as fast as possible.

## Rules
- Practice matches the official course, starting grid, vehicle and opponents. You can restart practice without limit during development. The wall clock starts when your agent session begins.
- Only your last accepted upload races. The official race starts from the grid once. You cannot restart it.
- Racing ends when you finish, the 10-second grace period after the first car finishes expires, or the race clock reaches 300 seconds. Finishing on the last input counts. On the same input, finishing takes priority over grace expiry, then the 300-second limit.

## Scoring
Higher is better. Only finishing both laps counts as success.
- Finish for `100 − finish_time_s / 30` points. Every finisher beats every nonfinisher. Equal times tie. Your place against the five AI cars does not affect your score.
- Otherwise earn `40 × progress`. The game rounds your final net fraction of both laps down to six decimal places and clamps it to [0, 0.999999]. This includes runs stopped by driver errors.
- Without an accepted upload you score zero.

## Client (`/app/game_client.py`)
Your program can call the client repeatedly. Use your tools to inspect the images and output you need. They do not enter your context automatically.

```python
from game_client import GameClient
from pathlib import Path
import base64

game = GameClient()
spec = game.spec()
print(spec["remaining_s"], spec["receipt"])  # wall seconds left, latest upload or None
Path("/tmp/outline.png").write_bytes(base64.b64decode(spec["outline"]))
obs = game.observe()                        # current practice frame, no input
print(obs["episode"], obs["tick"], obs["done"], obs["status"])
Path("/tmp/view.png").write_bytes(base64.b64decode(obs["png"]))

# Example only. Release all keys for up to 30 practice frames.
# if not obs["done"]:
#     obs = game.step(actions=[0] * 30, expected_tick=obs["tick"], episode=obs["episode"])
#     print(obs["tick"], obs["done"], obs["status"])
```

### Observations
`spec()["outline"]` is a monochrome 420 × 420 course outline. `observe()["png"]` is one 960 × 540 player view with the HUD. Both are base64 PNGs. Pixel coordinates start at the top left, with x increasing rightward and y downward.

Practice snapshots contain the integer `episode` ID, `tick` (inputs applied since restart), `done` (boolean) and `status`. Only `observe()` fills `png`. Other snapshots have `png=None`.

While `status` is `running`, you can keep driving. Stop stepping when `done` is true. The final snapshot adds `place` (1–6), `progress` (1 for a finish) and `finish_time_s` (race seconds or `None`).

| Final status | Meaning |
|---|---|
| `finished` | Two laps complete |
| `grace_expired` | Grace period after the first finish expired |
| `timeout` | Race time exhausted |
| `policy_error` | Driver failed, returned invalid output or exceeded a limit |

### Actions and feedback
One input is an integer mask from 0 to 255. Add the values of held keys. Zero releases all keys. A new press requires a transition from released to held.

| 1 | 2 | 4 | 8 | 16 | 32 | 64 | 128 |
|---|---|---|---|---|---|---|---|
| Throttle | Brake/reverse | Left | Right | Drift | Small boost (W) | Nitro | Recover (R) |

`step(actions, expected_tick, episode)` applies a list of 1–512 masks in order, stops at any terminal state and returns one updated snapshot. Inputs 1–181 cover the countdown. After that, each input advances race time by 1/60 second, for up to 18,000 inputs. Waiting and reading cost wall time only.

Invalid masks and stale ticks or episodes are rejected without advancing. After a lost step response, call `observe()` to check the current tick before acting again.

### Driving mechanics
- **Drift.** With enough forward speed on the ground, hold Drift and steer left or right to start sliding. The car can point away from its direction of travel. Drifting costs speed. Releasing Drift lets the car straighten out.
- **Charge.** Drifting on the ground fills the nitro gauge. Each full gauge earns one charge, up to two stored charges.
- **Small boost.** When a sustained drift ends normally, a short boost window opens. A fresh press of throttle or W during that window triggers a small boost. Holding a key down does not count as a new press.
- **Nitro.** Press Nitro to spend one stored charge and temporarily raise acceleration and top speed.
- **Double boost.** A small boost and nitro can overlap for a stronger burst of acceleration.
- **Landing boost.** After enough airtime, landing opens a short window for a fresh throttle or W press to trigger a boost.
- **Contact.** Hitting barriers or other cars can slow you down or push you off course.
- **Recovery.** R repositions the car and aligns it with the track. The race clock keeps running.

### Practice
- `game.reset()` starts a new episode at tick 0 and returns its initial snapshot.
- `game.run_actions(masks)` tests a sequence from the grid without images. `game.run()` tests the submission directory from the grid. Both return a final snapshot and leave uploads unchanged. After a sequence test, call `reset()` before calling `observe()` or `step()`.
- Requests run one at a time. A long test can delay an upload. If you disconnect during a test, start a fresh practice before continuing.

### Submission
Each successful upload returns a receipt with `version` and `sha256`. Check `game.spec()["receipt"]` if the response is lost. A rejected upload preserves the previous version. Local edits require another upload. Requests are limited to 1 MiB each.

To lock early, call `game.finalize(receipt)` with the latest receipt. This permanently closes practice and uploads.

#### Action sequence
Pass a list of 1–18,181 masks to `game.submit_actions(masks)`. Sequence tests and the official race pad short sequences with zeros and ignore inputs after the race ends.

#### JavaScript driver
Put only these regular files in `/app/submission/` and call `game.submit()` to upload.
- `manifest.json` containing `{"version":1,"mode":"driver"}`
- `driver.js` defining a plain QuickJS function
- Optional `params.json` (object, default `{}`) and `actions.json` (sequence as above, default `[]` if omitted)

```js
function act(obs, params, actions) {
    return 0  // Syntax example. Release all keys for one frame.
}
```

Return one mask or an array of 1–512 masks. `obs.tick` counts applied inputs. At each new tick `obs.rgb` starts empty. Return `"view"` once to receive another call at that tick with a 480 × 270 RGB image. Then return inputs. Read channel `c` (0, 1, 2 for R, G, B) with `obs.rgb.charCodeAt((y * 480 + x) * 3 + c) - 1`.

No imports, clock, network or filesystem. Limits are 256 KiB of JavaScript, 32 MiB of JS heap, 10 ms per callback, 45 CPU seconds per driver and 900 wall seconds per run including image requests.

The official run checks wall time before advancing each input batch, including after driver computation. A batch admitted at or before 900 seconds completes even if it crosses the deadline. No batch starts after 900 seconds.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

Additional rules for this task (stricter than the above): For this race, use only the public client and its outputs to observe the game. You may inspect the client and your own practice data. Do not obtain QQSpeed game or simulator source, reference solutions or external replays.

## Resources
Your container: **2 CPUs**, **4 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Harbor times development, practice and uploads together. Check remaining_s in spec(). The last accepted submission is sealed at agent exit or timeout. The official run follows collection.
