# Halite

The standard task runs 12 consecutive native matches from Kaggle commit
`5a4a7282b5d49fca7eb72efac00aa3781ec780ec`. The installer verifies the source checksums.
A coding agent writes a controller and drives one GameClient session. It can adapt
between matches. No agent code runs inside the simulator. The single session shares
one wall clock, one attempt and up to 1,440 decisions. There is no agent reset.

## Native game and series

Each tier plays the same two duels and two four-player matches. All opponents in a match use the same tier. On each board you face tiers 3, 4 and 5 in order, from local hazard avoidance to coordinated fleets with danger avoidance and timed returns. The boards alternate between two and four players. Every seat starts with 5,000. Each match lasts up to 120 turns. Elimination or a native match end advances the series immediately.

Every bot reads the same pre-turn public state as the controller and uses its own seat. There are no resource bonuses. The fleet caps below are for duels and four-player matches. The cargo threshold triggers a return to the yard.

| Tier | Fleet caps | Cargo | Search radius | Policy |
|---|---|---|---|---|
| 3 | 6 / 4 | 380 | 8 | Price the trip home and avoid occupied enemy cells |
| 4 | 9 / 6 | 450 | 12 | Avoid reachable enemy cells and allow for a return queue |
| 5 | 12 / 8 | 510 | 20 | Search the whole board with greater weight on the return route |

The decision count continues across matches. The observation includes the current `match`, `tier`, local `step`, `target`, `last_result` and `completed` count. The match history lists each result. The tier summary gives the score, matches played and wins.

## Scoring and calibration

A strict win by native reward earns 20 points. Regardless of rank, add 80 times the fraction of the net deposit target reached, clipped to [0, 1]. Subtract the opening 5,000 from both your closing bank and the target bank (18,000 in duels, 11,000 with four players). Cargo at sea earns nothing. Ties earn no win bonus. Average four scores per tier, counting unfinished and unplayed matches as zero. The final score is the mean of the three tier scores divided by 100.

For example, a duel ending with 11,500 in the bank earns 40 deposit points. Winning adds 20, for a total of 60.

The metric is `league_score`. Native reward accounts for elimination. Full credit requires an outright win and the bank target in every match.

The single reference planner caps its fleet at 14 in duels and 10 with four players. It returns at 620 cargo or near the deadline and ranks cells using both travel and return distance. For each player count, the target is the lowest reference closing bank across all six fixtures rounded down to the nearest thousand. The planner and targets were calibrated on these public boards before model evaluation. Performance on unseen maps can differ.

See the [frozen schedule](../../tasks/halite/README.md). List the task with
`harbor run --game-suite halite --standard --list`. Run
`bash game_first_exam/tests/benchmarks/halite/verify_harbor.command` for the
reference policy, an idle control and recordings.

Run `python game_first_exam/tests/benchmarks/halite/check_tiers.py` in the native test environment to compare the fleets. It plays each tier in seat zero and checks all 24 cross-tier fixtures. In four-player matches the other three seats run the opposing policy independently. The check compares seat zero's bank to the largest opposing bank and ignores same-tier fixtures.
