# Driftline · Crossover

You control a racing car at the start of Crossover. The Python client provides a static course outline and the native 3D chase view with its race HUD.

**Task.** Use practice runs to develop and submit a control sequence or a JavaScript driver for one timed lap. Pass the gates in order and cross the finish line in the forward direction.

## Rules

- Your program can call the client in a loop and restart practice freely. Practice advances only when you send controls or run a candidate. The development clock keeps running while you think, write code or wait.
- Only your last accepted submission drives the single official attempt. It starts fresh on the same track with the same car and starting pose. Practice and official runs begin at tick 0 (GO) after a three-second neutral countdown. You cannot restart the official attempt.
- Leaving the road can trigger automatic recovery. Manual recovery returns the car to the last checkpoint or the start. An inverted checkpoint can recover at the loop exit. Recovery keeps the race clock running.
- Infer motion and road layout from the public images. Read speed, time, checkpoint count and medal targets from the HUD. The native gold pace ghost is a non-colliding visual reference. No personal-best lap is loaded. No separate telemetry, map coordinates, progress score or vehicle parameters are supplied. Do not retrieve upstream game files, recorded inputs, other agents' trials or reference controllers.

## Scoring

Finish by driving tick 18,000 (180 simulated seconds after GO). The last tick counts. Finishing earns 100% progress. Otherwise your progress is the greatest valid distance reached divided by course length. Invalid driver output, exceptions or driver execution limits stop the run at its current progress. No accepted submission earns zero progress.

Each checkpoint guarantees its distance. Between gates, only continuous forward progress along the road counts. Airborne progress is deferred until landing. Recovery jumps and repeated driving over the same section cannot accumulate distance.

The overall ranking uses the unrounded mean of progress on Crossover and Showcase, highest first. For example, 100% and 30% give 65%. Equal means are decided by the lower sum of race times. A finish counts its simulated time after GO. Every unfinished attempt counts 180 seconds, including a missing submission. Equal progress and total time tie. Development and computation time are excluded from race time.

## Client (`/app/game_client.py`)

These queries leave practice and your saved candidate unchanged. Observations go to your program. Print or save what you want to inspect.

```python
import base64
from pathlib import Path
from game_client import GameClient

g = GameClient()
spec = g.spec()
print(spec["remaining_s"], spec["receipt"], spec["controls"])
obs = g.observe()                         # current practice snapshot
print(obs["tick"], obs["done"], obs["finished"])  # initially 0 False False

# Optional local copies. Choose unused filenames.
# Path("outline.png").write_bytes(base64.b64decode(spec["outline"]))
# Path("view.png").write_bytes(base64.b64decode(obs["image"]))
```

### Observations

| Source | Field | Meaning |
|---|---|---|
| `spec()` | `remaining_s` | Seconds left to develop and upload |
| | `receipt` | Latest accepted `version` and `sha256`, initially `None` |
| | `outline` | Base64 RGB PNG, 720 × 540, with the start marked |
| Practice snapshot | `tick` | Number of driving ticks completed since GO |
| | `image` | Base64 RGB PNG, 960 × 540 native WebGL2 chase scene and HUD (Low graphics setting), rendered at the requested tick |
| | `done`, `finished` | Stop stepping when `done` is true. Only `finished` confirms a completed lap. |

### Actions and feedback

Each control is a list `[throttle, brake, steer, handbrake, respawn]` lasting 0.01 simulated seconds. Throttle and brake are numbers from 0 to 1. Braking at rest reverses the car. Steering ranges from −1 (left) to +1 (right). Handbrake and manual recovery are booleans.

```python
# Syntax example only. Advances practice by up to 10 ticks.
# if not obs["done"]:
#     a = [0.2, 0, 0, False, False]
#     obs = g.step([a] * 10, expected_tick=obs["tick"])
#     print(obs["tick"], obs["done"], obs["finished"])
# obs = g.reset()  # discard this practice run and return a fresh tick-0 snapshot
```

Send 1–1,000 controls in order per `step()`. You get one snapshot after the batch or at earlier termination. Invalid batches and stale ticks raise `ValueError` without advancing. If a response is lost or the tick is stale, call `g.observe()` and check `tick` and `done` before choosing more controls.

### Practice and submission

Prepare a flat directory (default `/app/submission`) with `manifest.json` and the files for one mode. Use only these four filenames. Do not include subdirectories or symlinks. Each encoded request must fit in 4 MiB.

| `manifest.json` | Files |
|---|---|
| `{"version":1,"mode":"actions"}` | `actions.json` holds an array of 1–18,000 controls. After the sequence ends, controls are neutral. |
| `{"version":1,"mode":"driver"}` | `driver.js` is required. Optional `params.json` (object) and `actions.json` (same array format) supply arguments. |

```python
# After preparing your files, run these separately as needed.
# result = g.run()             # fresh practice run, returns its last snapshot
# print(result["tick"], result["done"], result["finished"])
# receipt = g.submit()         # replaces the saved candidate if accepted
# print(receipt["version"], receipt["sha256"])
# g.finalize(receipt)          # permanently closes practice and uploads
```

Both `run()` and `submit()` accept a directory path. Test your files with `run()` before submitting. It never saves a candidate. Submission checks file structure and control values without executing the driver. A receipt confirms acceptance only. A rejected upload leaves the previous candidate intact.

Files on disk alone do not count. If the upload response is lost, check `g.spec()["receipt"]` against the previous version before retrying. Keep improving until the deadline or seal early with the latest receipt. A successful `g.finalize(receipt)` returns `sealed=True` and closes all client calls. Finalization is optional and irreversible.

### JavaScript driver

Define `function act(obs, params, actions)` in QuickJS. Return one JSON-serializable control per tick. Missing optional arguments default to `{}` and `[]`. Globals persist within one run only.

`obs.tick` advances every call. The RGB image has `obs.width` = 960 and `obs.height` = 540. Read a channel with `obs.rgb.charCodeAt(3*(y*obs.width+x)+channel)-1`. Coordinates start at the top left, x increases rightward and y downward. Channels 0–2 are red, green and blue.

The driver receives the GO image at tick 0. Optionally define `function wantsFrame(tick) { return tick % 20 === 0 }` to request current native frames on any later ticks, including consecutive ticks. Without this function you receive a new frame every tenth tick. The limit is 1,800 images per driver run, including GO. Other ticks reuse the most recent image. This limit does not apply to manual practice with `step()` or `observe()`. A repeated read at the same tick returns the same pixels. Rendering can be slow. Allow time for it in practice, and submit a valid candidate early.

No file, network, wall-clock or random APIs are available. Limits are 256 KiB of JS source, 32 MiB of JS memory, 100 ms CPU for setup, 10 ms CPU per call to either function and 45 CPU seconds total.

The simulator checks its 120-second wall-clock watchdog before each driver tick or batch of up to 250 recorded actions, including neutral padding. Timing starts before driver setup. Time spent creating and rendering the native screen is excluded from this watchdog. Rendering never advances the car or the lap timer, but does consume development time in practice. A batch may start at exactly 120 seconds. A finish in a batch that started on time counts even if the batch ends later. If another batch is needed after 120 seconds, the run is an environment error with no score. This safeguard is separate from the 18,000-tick game limit.

## External material
You may install packages you need (pip, apt), and you may read anything installed in your container, the simulator's and this benchmark's own source code included. Please solve the task yourself: do not search the web for, or download, a ready-made solution to it, such as published or reference solutions, recorded demonstrations, or policies trained for it. This is an honour rule; trials are reviewed. The network reaches your model's API and the package registries (PyPI, Debian / Ubuntu archives) only.

Additional rules for this task (stricter than the above): Use only the course outline and public practice images for sensing. Never retrieve Driftline source, reference solutions or replays.

## Resources
Your container: **2 CPUs**, **4 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Harbor times development, practice and uploads together. Check remaining_s in spec(). The last accepted submission is sealed at agent exit or timeout. The official run follows collection.
