# Tank Maze Duel

[Original game by wesmcd6](https://github.com/wesmcd6/tank/tree/2d2156173b762705f0e1d094ec37a0b430ddc944) under the MIT license. Set TANKMAZE_PATH to an empty directory and run `python runtime_files.py "$TANKMAZE_PATH"` to fetch the pinned release for local use. Node is required.

The native game ends after ten points by either player or 120 live game seconds.
Each action advances up to 60 updates at 60 Hz. A point interrupts the action
and the automatic intermission finishes before the next observation. Each turn
input lasts 12 updates. Audio, canvas drawing, menus and local multiplayer
are omitted. The replay shows a schematic overhead view.

## Balanced random maps

The [12 independent matches](../../tasks/tankmaze/README.md) cover Rookie, Regular
and Veteran. For each tier we shuffle a fresh list of four map indices without
replacement, sharing one local Random(42) stream across the three draws. The
first random value passed to the native map selector is the midpoint of the
selected map's interval. Subsequent values use a fixed gameplay stream attached
to that tier and map. The schedule and stream IDs are public and reproducible.
Reference inputs were found by seeded search.

## Standard evaluation

At the native finish your score is your points divided by the combined points. A 0–0 finish earns zero. For an unfinished match divide by the larger of 10 and the combined points. A 10–5 finish earns 2/3, a 5–10 loss earns 1/3 and stopping at 1–0 earns 1/10.

The suite averages all 12 values of `score_share`. Step rewards are differences
in this metric. The win and success flags denote full credit only, even when
the player finishes ahead on points. The budget is 155 decisions and 210 seconds
of agent time per match. A match can stop early at a public budget limit.

Run `bash game_first_exam/tests/benchmarks/tankmaze/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 12 wins, a losing control and recordings without a model call.
