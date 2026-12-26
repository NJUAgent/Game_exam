# Tank Battle · 1v1 bot submission

**Task.** Write a C++20 bot to outscore another submission over 30 games. Control three tanks on a 15×15 board. Protect your base and destroy theirs.

**Offline rules** for all styles: `grep -n '^## ' /app/kit/RULES_en.md` lists sections on terrain, timing, respawns, upgrades and examples. Follow this task for practice and submission.

## Rules
- **Practice freely** against the isolated baseline or your own bots. Practice is unscored. Use `0 <= seed < 2^32`.
- **Submit one file** at `/app/output/bot.cpp` (regular file, 1–1,048,576 bytes). Only this file is evaluated. Do not include other files or hard links. Use the standard library and `tank.hpp`. The judge supplies the header and main, then rebuilds with `g++ -std=c++20 -O2 -static -pthread`. A missing, invalid or uncompilable submission loses the series against a valid one.
- **After collection**, the bots play both seats on each of 15 private maps with separate seeds. No resets, mid-series feedback or revisions.

## Scoring
The independent submission check gives 1 for a buildable entry and 0 for a rejected one. Compilation has a 100 s wall limit, a 90 s CPU soft limit, a 768 MiB address-space limit and a 16 MiB per-file limit. Only the paired series determines competitive rank.

Win **1**, draw **0.5**, loss **0**. Higher total wins the series. Equal totals draw.

Each base starts at 24 HP and loses at most 1 HP per turn, including friendly hits. Finish the whole turn before checking victory. A sole surviving base wins. If both fall together or both survive turn 300, compare `base_hp`, then `kills`, then `stars_eaten`. Higher wins at the first difference. All equal means a draw.

## Client (`/app/kit`)
```bash
cd /app/kit
tank-practice --help                  # read only
cat starter.cpp                       # buildable example

# Optional practice costs development time. Use fresh names to avoid overwrites.
# cp starter.cpp candidate.cpp         # edit your copy
# tank-practice play candidate.cpp baseline --seed 8 --out first
# tank-practice batch candidate.cpp baseline --seed 100 --games 8

# To submit, replace the previous submission atomically with your tested source.
# dst=/app/output
# cp candidate.cpp "$dst/bot.tmp" && mv "$dst/bot.tmp" "$dst/bot.cpp"
```

A practice game starts fresh. `play` puts the left bot in seat 0. Inspect `replays/first.html` or read `result` (winner, reason, turns), `orders` and `faults` in `replays/first.json`. A winner of −1 means a draw. The default eight-game batch swaps seats per seed across all four styles (`open`, `brick`, `water`, `steel`). Use `--style` to select one.

```cpp
#include "tank.hpp"
void init(const tank::State& s, int me);            // once per game
tank::Orders decide(const tank::State& s, int me);  // before each turn
```

### Observations
`me` is 0 (bottom) or 1 (top). Both bots see the same public state. `s.turn` counts completed turns, initially 0. Read terrain at `s.grid[tank::cell_of(x,y)]` (0–14, right/down from top left). Look up tanks separately with `s.tank[tank::tank_id(me,type)]`. The snapshot also includes both bases, bullets, supplies and stars. To simulate one turn, copy `s` to `next` and call `tank::step(next, seat0, seat1)` with both orders.

### Actions and feedback
Return one command per `Orders.cmd` slot (fast, fire, armor). Use `tank::STAY`, `tank::cmd_move(d)`, `tank::cmd_fire(d)` or fast-only `tank::cmd_move2(d1,d2)`. Use `tank::UP`, `tank::DOWN`, `tank::LEFT` or `tank::RIGHT`.

Both sides act simultaneously. A blocked first step still allows the fast tank's second step from its actual position. A shot while reloading or at bullet capacity becomes a stay for that tank. Check `tank::can_fire(s,i)` with the tank ID and inspect the next snapshot or replay.

A timeout or illegal reply (including two steps for fire or armor) makes all three stay. A valid reply resets the failure count. Three consecutive failures or process exit forfeit the game before resolving that turn. Simultaneous forfeits draw.

Each official bot runs offline with 512 MiB RAM and up to 64 processes and threads combined. Official replies have **2,000 CPU ms** for startup, `init` and the first decision together, then **50 CPU ms** per reply. Wall limits are 4 s then 2 s. All threads count. `tank::budget_left()` estimates remaining milliseconds on the calling thread only.

## External material
Use the supplied kit and your own code. You may play the baseline and inspect practice replays. Do not inspect, disassemble or extract the baseline implementation, obtain opponents' code or binaries, seek private schedules or judge data, or consult ready-made solutions or task-specific hints. Network access follows the run's allowlist.

## Resources
Your container: **2 CPUs**, **2 GiB of memory**, **256 processes and threads** and **4 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
