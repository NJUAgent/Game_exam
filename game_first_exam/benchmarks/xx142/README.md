# xx142-b2.exe

Eight independent time-loop puzzles use all eight original levels of [Ben Clark and Salvatore Previti's 2019 game](https://github.com/bencoder/js13k-2019/tree/39bd729b5f18f82bda6c7b1e094e70521c09fbfd). The [task index](../../tasks/xx142/README.md) links each recording and its frozen instruction.

## Native game

[The upstream MIT license](UPSTREAM-LICENSE) covers the bundled game. `native.mjs` combines settings, math, vectors, collision, level, levels, player, ghost and game from the pinned revision's `src/*.js` files. Browser drawing, sound, title and timer callbacks have inert substitutes. Three marked additions expose the game state, ghost histories and native exit contact for inspection. The original Game, Player, Ghost and Level code handles movement, wall slides, switch occupancy, door toggles, exit detection, ghost removal, replay and expiry. Node.js 18 or newer runs locally with no npm packages.

`engine.mjs` starts one native level at a time. It skips title and rewind animations by ticking through those states without player input. The same 20 Hz game clock advances by one playable tick per request, including pauses. A manual Backspace event (`back`) costs one step and records no extra movement. The adapter rewinds on expiry at 260 ticks unless the exit has been reached, in which case the level clears first. Automatic rewinds consume no extra step. At most four ghosts remain. They follow recorded vectors unconditionally, with native switch and exit checks using the engine's collision-adjusted position. A ghost's last recorded displacement and the release of its switches are one tick apart.

The eight reference routes and the losing control were also run against the unchanged upstream JavaScript with its rendering callbacks intercepted. Player and ghost positions, clock, switch counters and door states matched the driver at all 4,388 input steps. The native test suite compares a diagonal wall slide and a ghost replay against direct button input into Game.

## Evaluation changes

The symbolic observation exposes the full active level, including collision lines, switch modes and door links, instead of the scrolling WebGL camera. It does not include future maps, recorded movement vectors or planned actions. The audit fingerprint includes a digest of current and prior movement histories. The schematic replay draws the live map and clocks once at startup and after every decision. The common recorder encodes at 6 fps, so playback is slower than the native 20 Hz clock. The trusted action log retains every tick.

Exit contact completes one independent exam. Rewinds do not end the exam. The verifier checks the selected level sequence, contact coordinates against the original exit radius, loop lengths, manual rewind costs, final clock and total step count. It checks the simulator log without running the controller again.

| Exam | Native level IDs | Decision limit | Reference steps | Planning challenge |
|---|---|---:|---:|---|
| echo | 0 | 780 | 190 | Hold one momentary switch while moving on |
| fork | 1 | 1820 | 644 | Coordinate separate branches and two doors |
| parity | 2 | 520 | 242 | Account for switches that act on the same doors |
| passage | 3 | 1040 | 562 | Chain a persistent toggle with momentary controls |
| toggles | 4 | 520 | 171 | Time the effects of earlier paths |
| relay | 5 | 1300 | 518 | Coordinate switches at a junction |
| rings | 6 | 1300 | 658 | Synchronize long detours |
| core | 7 | 1040 | 623 | Pass through two nested barriers |

The suite follows the original level order. Each action budget covers the reference route with room to retry portions of a loop.

## Standard evaluation

Each native level is one independent exam. Exit contact earns 1 and every other valid result earns 0. The progression score adds the points for cleared levels in original order (2, 4, 6, 8, 12, 16, 22 and 30), up to 100. The standard Harbor mean still reports the fraction of levels cleared. A failed level never blocks another.

Run `bash game_first_exam/tests/benchmarks/xx142/verify_harbor.command` to verify all eight routes and the losing control.

## Progression score

Run the following command at the repository root with one complete GameRecords summary or one summary per level. Supply exactly one valid trial per level, all from the same model and frozen tasks.

```sh
python3 game_first_exam/tests/benchmarks/xx142/progression.py jobs/JOB_NAME/game-report/summary.json
```

The versioned calculator (`xx142-progression/1`) reports points per level, total points, clears and clear rate. It reads the original summaries without overwriting them. The last two levels account for 52 points. The weights prioritize later levels and were chosen after the initial calibration run. Level order does not imply measured difficulty. Report both metrics when comparing agents.
