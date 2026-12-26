# LLM Racing · Six-circuit championship

You control one open-wheel car. It is already moving when your code takes over at the start line.

**Task.** Write one JavaScript driver to set valid flying laps on as many official circuits as possible. For track formats, controls, limits and troubleshooting, run `grep -n '^## ' /app/kit/DRIVER_SPEC.md` and read the relevant sections.

## Rules
- **Practice** on `monaco`, `silverstone` and `portimao`. Every run starts fresh. You can run as many checks and laps as fit in the wall-clock budget.
- **Submit** a self-contained UTF-8 ES module at `/app/output/driver.js` (at most 256 KiB). Edit the starter there. Use a regular file, without links. A missing, blank, invalid UTF-8, oversized or unchanged starter file means `NO ENTRY`.
- **Stop** once the final file is saved. After collection the same file runs once per circuit, with fresh module state and no retries. There are six official circuits, including three unavailable for practice.
- On timeout or abnormal exit, an eligible file without a clean practice finish falls back to the latest clean practice source if available. Clean means a finish with zero off-tracks and zero strikes. Short checks never qualify.

## Scoring
Pass both sector checkpoints in order and finish within 300 simulated seconds of crossing the start line. Any recorded excursion more than 1 m beyond either white line by the car's centre deletes the lap, even if you finish. The crossing is checked before track limits on the same physics step. Retirements and timeouts also give no time.

Rank by valid circuits (more first), then by mean valid lap time (lower first). Exact ties share rank. With no valid laps you have no mean. All six valid laps are required for full success. Practice results and development time do not count.

## Client (`/app/kit/racing.py`)
```sh
python3 /app/kit/racing.py status  # tracks, time_left_s, practice_used (read only)
grep -n '^## ' /app/kit/DRIVER_SPEC.md
# Both commands below run the current driver and cost wall time.
# python3 /app/kit/racing.py validate silverstone --out /app/check  # up to 10 simulated seconds
# python3 /app/kit/racing.py practice silverstone --out /app/lap    # one attempt, increments practice_used
```

### Observations
Optional `init(track, car)` receives the current circuit's geometry and public car parameters once. Required `step(t)` receives telemetry at 50 Hz, starting at `t.t = 3` s and `t.lapTime = 0`. These inputs go to your driver. See `/app/kit/driver.d.ts` for fields and units.

### Actions and feedback
Return `{ throttle, brake, steer }` each step. The driver has 64 MiB of memory, 20,000 compute units for initialization and 20 per step. Throttle and brake range from 0 to 1, steer from −1 to 1 (positive left). Finite values are clamped to range. Missing or non-finite controls retain their previous values and incur a strike. Three strikes end the run.

Use your tools to inspect `summary.json` in the chosen output directory. Only a numeric `classification[0].lapTime` gives a valid time in seconds. Even `FINISHED` or `ok: true` can mean no time. A short check normally ends with `TIME UP`. See `log.txt` for driver output and `telemetry.csv` for full practice data.

## External material
You may use the supplied starter, the driving kit, the listed practice circuits and the practice service. For each official circuit, your frozen driver may use the inputs supplied to its callbacks. Do not use outside drivers, reference replays, external search tools or other task-specific materials. Do not seek track files outside the supplied kit, private simulator state, verifier data or other trial artifacts. Work offline using the supplied materials.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Harbor times development and practice together. Check `status` for remaining wall time. Save `/app/output/driver.js` before the cutoff. Official laps run after collection.
