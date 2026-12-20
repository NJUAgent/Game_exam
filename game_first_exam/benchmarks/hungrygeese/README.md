# Hungry Geese

One coding task runs 20 consecutive four-player matches with no reset. Each match
uses the Kaggle interpreter at commit `5a4a7282b5d49fca7eb72efac00aa3781ec780ec`.
The installer verifies source checksums. The agent writes a controller that runs
in the agent container and uses the public Python client for the whole series.
It can adapt between matches. The simulator never executes player code.

## Game protocol

Seat 0 plays on an 11-column, 7-row wrapping board. The available moves are
NORTH, EAST, SOUTH and WEST. Bodies are head first. A cell is row * 11 + column.
Eating adds a segment. A hunger event removes a segment every 40 turns.
Avoid immediate reversals, occupied cells and simultaneous head collisions.

The observation includes the one-based match number, opponent tier, completed
count and most recent result. The inner step starts at zero on every map.
The client uses the monotonically increasing outer step. Each match runs for
up to 199 turns. Elimination of seat 0 or a native match end immediately
records the outcome and advances to the next map.

## Scoring and calibration

The metric `win_rate` is the number of outright wins divided by 20. Native
scores compare survival time, then length. Ties for first, early exits with
rivals still playing and uncompleted matches yield zero. Length and turns
remain in the ledger for analysis. Binary success and `win` require all 20 wins.

Version 5 keeps the 20 consecutive maps, scoring and 600-second limit of
version 4. Each block has a fixed lineup. The observation includes the block
name in `tier` and the policies for seats 1 through 3 in `opponents`. The
verifier checks each lineup against the schedule. Each seat observes the
same public board and chooses independently before any action is applied.

| Block | Seeds | Seat 1 | Seat 2 | Seat 3 |
|---|---|---|---|---|
| basic | 201–205 | basic | greedy | pressure |
| greedy | 206–210 | space | search | probe |
| space | 211–215 | search | pressure | probe |
| search | 216–220 | pressure | probe | probe |

The first four policies retain their previous rules. Basic follows food
on the wrapping board with immediate collision checks. Greedy searches for
reachable food and escape routes. Space compares arrival times in connected
territory. Search forecasts moving tails and checks second moves.

Pressure and probe search legal routes three and four moves ahead respectively.
They update their projected body for visible food and hunger events, estimate
when rival tail cells clear and compare arrival times to contested food and
escape cells. In a duel, a longer goose may contest the same cell because
simultaneous elimination preserves the previous turn's length advantage.
These forecasts cannot see future food spawns or actual rival moves.

We compared two existing policies and the two new policies in a mixed field
on 100 separate maps (seeds 8001 through 8100). Rotating each policy through
all four seats produced 400 games and three tied first places.

| Policy | Outright wins |
|---|---:|
| greedy | 51 |
| search | 61 |
| pressure | 127 |
| probe | 158 |

Run `python game_first_exam/tests/benchmarks/hungrygeese/tournament.py` with
the native engine installed to reproduce the comparison. The table measures
a mixed field. Performance against the scheduled lineups varies with the
controller and map.

See the [frozen schedule](../../tasks/hungrygeese/README.md). List it with
`harbor run --game-suite hungrygeese --standard --list`. Run
`bash game_first_exam/tests/benchmarks/hungrygeese/verify_harbor.command`
for the reference policy, a reversal control and recordings. Older single-match
demos illustrate the previous suite.
