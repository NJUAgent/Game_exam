# Soccer Arena · Agent duel

Write one JavaScript brain to coach eleven players against another agent's sealed brain. You have **1,800 seconds** to develop, practice and save your entry. Formal play starts later.

For view fields, orders and failure handling, search `/app/soccer/kit/ARENA_BRAIN_API.md` with `grep -n '^#' /app/soccer/kit/ARENA_BRAIN_API.md`.

## Rules

- Save a nonblank, regular UTF-8 file at **`/app/output/submission/brain.js`** (at most 65,536 bytes). Define `function decide(view)` in a self-contained script without imports, files or network access.
- Your file is sealed at session end or timeout. Practice never submits it. Each formal match starts fresh, runs for two five-minute halves plus stoppages (90 game minutes) and allows no edits or resets.

## Scoring

Maximize **your expected goals (xG) minus theirs**. Each shot contributes its estimated scoring chance. Goals and wins are reported separately. The series averages four differences per seed (twice home, twice away), then averages seven seeds. All 28 matches must finish normally for a series score. A positive average wins, zero draws and a negative average loses.

A missing, invalid or unloadable file cannot enter. A sole valid entrant wins by forfeit. A failure requiring rollback ends that formal match with a policy failure. Neither case produces a complete series score.

## Client

```bash
ls /app/soccer/kit
# After saving your file, uncomment to spend development time and disk on one practice match.
# practice --brain /app/output/submission/brain.js --mode short --seed 1 --out /tmp/game1
# python3 -m json.tool /tmp/game1/result.json
```

## Observations

Your brain gets a read-only view of both teams, ball, possession, phase, restarts and goals. You always attack +x (metres). The engine simulates at 60 Hz and requests decisions at 10 Hz.

## Actions and feedback

- Return orders keyed by your player IDs (0–10), e.g. `{7: {type: "moveTo", x: 10, z: -5}}`. The engine handles players without usable orders. Allow 20 ms per call (100 ms for the first five after load) and keep JSON within 8 KiB.
- `practice` blocks until completion. Both `short` (20 simulation seconds per half) and `fast` (300) are accelerated. Use `--seed` 1, 2 or 3, `--side home` (default) or `--side away`, and a new `--out` directory each time. Omit `--opponent` for the supplied baseline, or pass another script or the same file for self-play.
- In `result.json`, check `reason` and `side`. Arrays `score`, `xg`, `shots`, `health` and `versions` are **home first**. `xgd` and `digest` use your perspective. A practice rollback can reload the original code. Check `digest.incidents` even after a finished game. Compare validated orders in `orders.csv` with positions in `tracking.csv` and events in `events.csv`.

## External material
You may use installed tools and the supplied Brain API. Develop your own strategy. Do not look up or download a solution, a trained policy or reference gameplay.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Save `/app/output/submission/brain.js` before you finish. The file is sealed at session end or timeout. Formal matches follow development. Check `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` for your remaining development time.
