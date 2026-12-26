# LLM Racing driver guide

Both events use this interface. Check the task for the official circuit count and scoring. Run `python3 /app/kit/racing.py status` to list this task's practice circuits and remaining wall time.

## What file runs?

Edit `/app/output/driver.js`. The original starter is `/app/kit/baseline-driver.js`. It can run in practice, but submitting an identical copy gives no entry. Save a regular file, at most 262144 bytes in UTF-8. Use one self-contained JavaScript ES module. The declarations in `/app/kit/driver.d.ts` document the interface. TypeScript syntax in the submission fails to load.

- Export a synchronous `step(t)` function. You may also export `init(track, car)`, called once before the first step. Module variables persist between steps on one circuit only.
- Each run uses a fresh QuickJS instance. No imports, files, network, timers, `Date` or Node APIs. The random sequence can differ between practice and official runs.
- The driver has 64 MiB of memory and a 1 MiB stack. Compute limits are 20,000 units for initialization and 20 per step. One unit is roughly 10,000 interpreter operations. See `usage.init`, `usage.stepMax` and `usage.steps` in the summary for initialization cost, peak step cost and call count.
- In checks and practice, `log(...)` and `console.log(...)` write to `log.txt` (up to 500 lines, truncated at 300 characters per line). Official logging is disabled.

## Which track data do I get?

Every circuit supplies its own `track` to `init`, even if unavailable in practice. The car runs alone. Distances are metres, times seconds and angles radians counterclockwise from the positive x-axis.

| Input | Meaning |
| --- | --- |
| `track.id`, `track.length` | Circuit ID and centreline length in metres |
| `track.samples[i]` | Closed loop of centreline samples with `x`, `y`, `heading`, `curvature` (1/m, positive left), `widthLeft` and `widthRight` (distances to the white lines) |
| `track.sampleSpacing` | Sample interval in metres, about 2. Sample `i` has `s = i * track.sampleSpacing`. The first sample follows the last. |
| `track.sectors` | Two distances from the start in metres, marking the ends of sectors 1 and 2 |
| `car` | Public parameters including width, power, steering angle and actuator rates. See `/app/kit/car-public.json`. Tyre and aerodynamic coefficients are hidden. |

The practice files in `/app/kit/tracks/<id>.json` are raw inputs. Each `points` row is `[x, y, widthRight, widthLeft]` in metres and `sectors` holds fractions of a lap. The simulator resamples the centreline and converts the sector positions to metres for `init`.

## What does a step do?

A three-second automatic run-up puts the car on the line at circuit-dependent speed with full throttle. Your first call sees `t.t = 3` and `t.lapTime = 0`. Each call observes the car before applying the next command for up to 20 ms (ten 2 ms physics steps).

| Telemetry | Meaning |
| --- | --- |
| `s`, `n`, `sector` | Distance along the centreline, wrapping at the line, lateral offset (positive left), current sector (1–3) |
| `yaw`, `headingError` | Car direction and its difference from the centreline heading, wrapped to (−π, π] |
| `speed`, `vx`, `vy` | Speed, forward velocity and leftward velocity in m/s |
| `ax`, `ay`, `yawRate` | Forward and leftward acceleration in m/s², rotation in rad/s (positive left) |
| `surface`, `offTrackWarnings` | Surface at the car's centre and number of recorded excursions. Surface alone does not decide validity. |

Return an object with three finite numbers. `throttle` and `brake` range from 0 to 1. `steer` ranges from −1 to 1 as a fraction of `car.maxSteer` (positive left). The same fields in telemetry are actual actuator positions. They can lag the commands because the rates are limited. The car is rear-wheel drive. Acceleration, braking and cornering share tyre grip. Grip varies with surface and aerodynamic load.

## Why did the lap fail?

- **Deleted lap.** The centre exceeds the left or right white line by more than half the car width (1 m). One recorded excursion invalidates the lap permanently, even after rejoining. It need not stop the run.
- **Finish.** Forward progress must pass both sector marks in order and reach one circuit length. Timing is interpolated at the crossing. The finish is checked before track limits, collisions, stall and timeout on that same physics step. No driving after the finish affects the result.
- **DNF: CRASHED** means barrier contact above 12 m/s. Slower contact stops the car but allows driving to resume. **DNF: STALLED** means speed stayed below 1 m/s for more than 10 s.
- **DNF: ECU FAILURE** follows a load or initialization failure, or the third strike. A thrown error, step budget overrun or non-object result adds a strike and keeps the previous command. Missing or non-finite controls cause one strike per call and retain the previous values for those fields only. Finite out-of-range values are clamped without a strike.
- **TIME UP** ends a short check at 10 s or a full attempt at 300 s after the start line. Neither gives a valid time.

## How do I inspect or recover a run?

Use the commands in the task. Both driving commands read the submission path by default. `--driver PATH` tests another file without copying it into the submission path. Use a fresh `--out DIR` per run to avoid reading stale files. The default directory is `/app/practice`.

- In `summary.json`, read `classification[0]`. Check `status`, `offTracks`, `strikes` and `errors`. On a finish, `lap.time` and the three durations in `lap.sectors` can be present even when `lap.valid` is false. Only `lapTime` counts. The top-level `ok` means zero strikes and either `FINISHED` or `TIME UP`.
- `practice` adds `telemetry.csv`, one row per step call, rounded to three decimal places. Its `t` includes the run-up. An early load failure can leave only the header. A failed lap still counts as a practice attempt. `validate` writes no CSV and never increments the count.
- If a response is lost, check `status`. Retry the same command, track and source with `--request-id ID` using the ID printed before the request. A cached reply repeats its original counters and time. Query `status` for current values. Use a new ID for a changed request.
- An unavailable track or oversized source is rejected before driving. A run must return to the service within the practice window. No separate submission command is needed.
