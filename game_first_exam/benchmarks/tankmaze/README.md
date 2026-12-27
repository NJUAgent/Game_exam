# Tank Maze Duel

[Play Tank](https://wesmcd6.github.io/tank/) · [Pinned MIT release by wesmcd6](https://github.com/wesmcd6/tank/tree/2d2156173b762705f0e1d094ec37a0b430ddc944) · [Match list](../../tasks/tankmaze/README.md) · [Verification](VALIDATION.md)

The browser game draws one of four 21 × 13 mazes at the start of each match.
Both tanks respawn on that maze after each point. Steer the hull to aim. Each
tank can have one shell in flight. A shell can bounce twice. After the first bounce it can also hit
the shooter. A tank that hits a mine gives a point to its opponent. The first
tank to ten points wins. At 120 seconds of live play the higher score wins
and a tie stands.

## Match selection

Each suite covers every pair of map and opponent exactly once. Rookie takes
longer to aim and fire. Regular leads moving targets a little. Veteran leads
them more accurately and reacquires targets faster. All three controllers
come from the pinned game.

- `tankmaze` retains Crossroads, Bunkers, Pinwheel and Gauntlet. For each tier
  we shuffle a fresh copy of this list without replacement using the same
  Random(42) stream across the three draws. The gameplay stream for each pair
  is unchanged from the previous release.
- `tankmaze-expansion` substitutes four custom layouts in a fresh game instance
  before the original map selector runs. Only the walls, mines and spawn
  positions change. Its twelve tasks record the gameplay seeds directly.

| Custom layout | Tactical choice |
| --- | --- |
| Slalom | Weave through staggered walls or follow the long outer lane. |
| Viaduct | Cross the central firing lane or approach from behind the side walls. |
| Citadel | Use the central corners for cover or flank the mine cluster. |
| Fork | Choose which side of the blocks to leave by and watch the opposite exit. |

The first random draw selects the scheduled map using the midpoint of its
interval. Subsequent draws follow the fixed gameplay stream. Each custom
map has rotational symmetry and at least one route between the spawns that
avoids mines and their four edge neighbours.

## Controls and scoring

The coding controller uses GameClient to read the grid, both tanks, live
shells, score and clock. It sends one of 18 input combinations per decision.
Each input advances up to 60 native updates at 60 Hz. Turning lasts for the
first 12 updates. A point ends the input and the automatic intermission runs
before the next observation. The simulation waits between decisions. This
interface omits the browser menus, sound and two-player mode. Recordings use
an overhead schematic. The agent has 155 decisions and 210 wall-clock seconds.

At the native finish, divide the player's points by the combined points.
A 0–0 finish earns zero. For an unfinished match divide by the larger of 10
and the combined points. A 10–5 finish earns 2/3, a 5–10 loss earns 1/3 and
stopping at 1–0 earns 1/10. Step rewards are changes in this share.
The benchmark's `win` and `success` flags mean full credit (a share of 1).
The native winner is determined by comparing the points.

Report the two suites separately. Each score is the mean of its 12 shares.
Keep incomplete runs out of the ranking. Equal scores share rank.

## Reproduce the checks

From this directory, set `TANKMAZE_PATH` to an empty directory and run
`python runtime_files.py "$TANKMAZE_PATH"` to fetch and verify the release.
Export that variable for local runs. The test image already contains the page.

From the repository root, run the following with Node 18+ and the project
Python environment. The first command compares the controller against keyboard
input on the complete game script at the same simulated clock. The second
uses Docker and Harbor to run 24 reference matches and two idle controls.

```sh
node game_first_exam/tests/benchmarks/tankmaze/compare_native.cjs
bash game_first_exam/tests/benchmarks/tankmaze/verify_harbor.command
```
