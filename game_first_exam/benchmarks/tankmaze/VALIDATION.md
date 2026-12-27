# Tank Maze Duel verification

## What changed

The original 12 pairings keep their mazes, opponents, opening states, time
limits and scoring. The separate `tankmaze-expansion` suite adds 12 matches
on four custom maps. Both run [the pinned Tank script](https://github.com/wesmcd6/tank/tree/2d2156173b762705f0e1d094ec37a0b430ddc944).
The expansion supplies its own maze data before the match starts. Different
walls, mines and spawns change the available routes and lines of fire.
Neither suite changes the computer's steering, aim, projectile physics,
respawns or match clock.

All 24 tasks use the coding entry. The public GameClient exposes the grid
and numeric state, accepts an input combination and advances the simulation
on that call. The controller can plan between calls within the wall-clock
budget. The schematic replay is for review. The [interface notes](README.md)
describe how the fixed input duration differs from keyboard play.

## Checks

- Upstream `a95d802ad086` is included. The static checks passed for all 68
  frozen tasks on this branch. Harbor 0.31.0 listed 12 tasks in each suite.
  Both coding previews selected the task instructions.
- In Docker, the full game script received keyboard events and ran at the
  same fixed 60 Hz as the adapter. All 72 openings and 5,811 decisions
  matched across the reference, mixed-input and idle runs. The comparison
  covered map, tanks, shells, score, clock and end state, including five
  clock expirations. It excluded rendering and audio. The expansion used
  the same custom layouts in both runs.
- Across 20 additional seeds (9301–9320) on the four expansion maps and
  three tiers, waiting, firing straight ahead and rotating to fire each
  lost all 240 matches. Their mean shares on a 100-point scale were
  0.79, 0 and 0. These diagnostic matches do not contribute to the score.
- Harbor ran both reference suites with Docker isolation. Only the simulator
  was reachable from the controller. The independent verifier had no network.
  Image records, monitor samples, task digests, action sequences, reward
  sums, terminal states and replay frame counts passed inspection. Resource
  monitoring used the default report-only setting with no limit violation.
- The staged idle controls for debut and slalom-rookie earned zero. The
  controls replace only the solver, preserving the frozen offline instructions.
  No language model was called.

## Reference results

Each suite has its own score. Average the twelve shares equally within that
suite. Use complete runs and give tied scores the same rank. The tables show
the gameplay seed. The original suite uses seed 42 for its map shuffle.
Recordings include the initial frame.

### `tankmaze`

| Family | Map | CPU | Stream | Decisions | Frames | Points | Share |
| --- | --- | --- | ---: | ---: | ---: | --- | ---: |
| debut | PINWHEEL | ROOKIE | 49 | 60 | 61 | 10–0 | 1.0 |
| circuit | BUNKERS | ROOKIE | 48 | 58 | 59 | 10–0 | 1.0 |
| corners | GAUNTLET | ROOKIE | 28 | 80 | 81 | 10–0 | 1.0 |
| gates | CROSSROADS | ROOKIE | 47 | 60 | 61 | 10–0 | 1.0 |
| sprint | GAUNTLET | REGULAR | 1 | 60 | 61 | 10–0 | 1.0 |
| escort | PINWHEEL | REGULAR | 64 | 51 | 52 | 10–0 | 1.0 |
| patrol | CROSSROADS | REGULAR | 62 | 55 | 56 | 10–0 | 1.0 |
| rally | BUNKERS | REGULAR | 63 | 60 | 61 | 10–0 | 1.0 |
| chase | BUNKERS | VETERAN | 78 | 54 | 55 | 10–0 | 1.0 |
| series | GAUNTLET | VETERAN | 1 | 78 | 79 | 10–0 | 1.0 |
| streak | PINWHEEL | VETERAN | 79 | 54 | 55 | 10–0 | 1.0 |
| champion | CROSSROADS | VETERAN | 77 | 54 | 55 | 10–0 | 1.0 |

### `tankmaze-expansion`

| Family | Map | CPU | Stream | Decisions | Frames | Points | Share |
| --- | --- | --- | ---: | ---: | ---: | --- | ---: |
| slalom-rookie | SLALOM | ROOKIE | 101 | 120 | 121 | 10–0 | 1.0 |
| viaduct-rookie | VIADUCT | ROOKIE | 102 | 60 | 61 | 10–0 | 1.0 |
| citadel-rookie | CITADEL | ROOKIE | 103 | 60 | 61 | 10–0 | 1.0 |
| fork-rookie | FORK | ROOKIE | 104 | 90 | 91 | 10–0 | 1.0 |
| slalom-regular | SLALOM | REGULAR | 111 | 90 | 91 | 10–0 | 1.0 |
| viaduct-regular | VIADUCT | REGULAR | 112 | 90 | 91 | 10–0 | 1.0 |
| citadel-regular | CITADEL | REGULAR | 113 | 40 | 41 | 10–0 | 1.0 |
| fork-regular | FORK | REGULAR | 114 | 92 | 93 | 10–0 | 1.0 |
| slalom-veteran | SLALOM | VETERAN | 121 | 80 | 81 | 10–0 | 1.0 |
| viaduct-veteran | VIADUCT | VETERAN | 122 | 50 | 51 | 10–0 | 1.0 |
| citadel-veteran | CITADEL | VETERAN | 123 | 50 | 51 | 10–0 | 1.0 |
| fork-veteran | FORK | VETERAN | 124 | 70 | 71 | 10–0 | 1.0 |

## Reproduction

Run from the repository root after [setting up the pinned page](README.md#reproduce-the-checks).

```sh
python ci_checks/check-games.py
harbor run --game-suite tankmaze --standard --for-agent-type coding --list
harbor run --game-suite tankmaze-expansion --standard --for-agent-type coding --list
node game_first_exam/tests/benchmarks/tankmaze/compare_native.cjs
node game_first_exam/tests/benchmarks/tankmaze/check_stationary.cjs
bash game_first_exam/tests/benchmarks/tankmaze/verify_harbor.command
```
