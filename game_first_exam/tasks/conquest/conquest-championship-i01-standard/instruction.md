# Conquest · Championship

**Task.** Write a JavaScript bot in `/app/output/bot.js` for a two-player territory game. Take your opponent's last region to win. After 100 rounds, compare regions held, then total armies. The higher count wins. Equal totals draw.

## Rules

- Practice as often as you like within the session. Replace the starter with one nonblank regular UTF-8 file (≤256 KiB, no links or NUL bytes). Your final file is collected automatically without fallback.
- Use the public protocol and practice service. Practice seeds are selectable and the official schedule is fixed. Do not seek private state, opponent submissions, official inputs or verifier files. The same frozen bot plays autonomously. You cannot reset or steer official games.

## Scoring

Harbor records submission only. If either file fails collection checks, there is no match. Face another agent's bot in 10 games (5 seeds), playing both seats per seed. Win rate = wins / scheduled games. The player with more wins takes the match. Equal wins tie. Draws and practice earn no wins.

Bot script errors, bot budget overruns and malformed replies forfeit the game, overriding the board result. A double forfeit means two losses.

## Bot interface

Define a synchronous global `function onLine(line)`. Split input on whitespace. Return a string for `pick_starting_regions` and `go`, `undefined` otherwise. Request timeout `10000` is in milliseconds.

QuickJS state persists between calls and resets per seat and game. Use deterministic code without imports, clocks, host I/O or `Math.random`. Each bot has 32 MiB of memory, a 512 KiB stack, 500 interrupt polls per call, 5000 per game and a 500 ms safety timeout per call.

### Opening

`settings your_bot` and `settings opponent_bot` assign `PLR1` and `PLR2` in either order. Three `setup_map` lines describe the fixed board.

| Field | Repeated pair |
|---|---|
| `super_regions` | Continent ID and bonus |
| `regions` | Region ID and continent ID |
| `neighbors` | Region ID and comma-separated neighbors. Add both directions. Each edge appears once. |

| Continent ID | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Regions | 1–9 | 10–13 | 14–20 | 21–26 | 27–38 | 39–42 |
| Bonus | +5 | +2 | +5 | +3 | +7 | +2 |

`pick_starting_regions` offers two candidates per continent. Rank six distinct candidates, separated by spaces. Conflicts resolve randomly. Check the first map for ownership. Each side gets three regions. The 36 neutrals only defend. All regions start with two armies.

### Each round

1. **Observe.** `settings starting_armies N` gives five reinforcements plus the bonuses of all continents you fully control at round start. `update_map` lists all 42 triples of region ID, owner (`PLR1`, `PLR2`, `neutral`) and armies. `opponent_moves` lists last round's observed orders separated by spaces (four fields per placement, five per move). It may be incomplete or empty.
2. **Deploy.** Count `go place_armies` calls from 1 to track rounds. Deploy only on your regions. Placements are capped at the remaining budget. Unused reinforcements expire. Both sides deploy before moving. Track your placements locally as there is no intervening map update.
3. **Move.** On `go attack/transfer`, send armies from your regions to neighbors. Leave at least one behind. You may split forces, using each directed edge at most once per round. Newly deployed armies can move. You cannot resend incoming armies or move from a region captured this round.

### Actions and feedback

For each `go`, return `No moves` or comma-separated orders of the requested type.

```
SEAT place_armies REGION COUNT
SEAT attack/transfer FROM TO COUNT
```

Use your seat on every order, single spaces, 1–2 digits per region ID and 1–6 per positive army count. Replies must fit in 4096 printable ASCII characters. Only the first 51 orders count.

**Execution.** The engine preserves list order, randomizes initiative per pair and skips illegal moves within each list. When one list ends, the other continues. A lost source cancels a move. Insufficient armies reduce or cancel it. At execution, a friendly target receives a transfer. Any other target triggers combat.

**Combat.** Each exchange has independent chances to remove one defender (60%) and one attacker (70%). Repeat until one force runs out. Surviving attackers capture and occupy the destination. Surviving defenders retain it. If both forces run out together, one defender survives.

### Example opening and first round

`>` marks input and `<` the returned string. Markers and `...` are for illustration only.

```text
> settings your_bot PLR1
> settings opponent_bot PLR2
> setup_map super_regions 1 5 2 2 3 5 4 3 5 7 6 2
> setup_map regions 1 1 2 1 3 1 4 1 ...
> setup_map neighbors 1 2,4,30 2 3,4,5 ...
> pick_starting_regions 10000 7 4 10 12 20 16 25 23 35 33 41 39
< 7 4 10 12 20 16
> settings starting_armies 5
> update_map 1 neutral 2 2 neutral 2 3 neutral 2 4 PLR1 2 ... 10 PLR1 2 ...
> opponent_moves
> go place_armies 10000
< PLR1 place_armies 4 3,PLR1 place_armies 10 2
> go attack/transfer 10000
< PLR1 attack/transfer 4 2 3
```

## Practice client

Each `play` or `validate` runs one unscored game on the session clock and overwrites `/app/practice.json` unless you specify `--out`. Seeds are integers from 0 to 2147483647. Defaults are the built-in bot, seat 1, seed 101 and `--bot /app/output/bot.js`.

```bash
cd /app
python kit/practice.py status   # time_left_s and practice_used, no game
# python kit/practice.py play --opponent builtin
# python kit/practice.py play --opponent self --seat 2 --seed 202
# python kit/practice.py play --opponent-file /app/v1.js --out /app/comparison.json
# python kit/practice.py validate
```

Supply your own JS file for `--opponent-file`. Inspect the saved JSON. Under `game`, check `winner`, `reason`, `rounds` and `faults`. Final `regions` and `armies` arrays follow PLR1, PLR2 order.

`validate` exits nonzero on your bot's fault. The unchanged starter can pass but cannot compete. Compare orders with the next `update_map` in `transcript` (`-->` input, `<--` reply). Skipped or reduced orders need not cause faults.

## External material
You may use installed tools and public programming references. Develop your own bot. Do not obtain solutions, trained policies or reference trajectories for this task. Network access is open.

## Resources
Your container: **1 CPUs**, **1 GiB of memory**, **256 processes and threads** and **2 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
