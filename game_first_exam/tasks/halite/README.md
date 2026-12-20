# Halite · three opponent tiers

One [coding task](halite-league-i01-standard/) plays all 12 matches in order with a shared time budget.

A strict win by native reward earns 20 points. Regardless of rank, add 80 times the fraction of the net deposit target reached, clipped to [0, 1]. Subtract the opening 5,000 from both your closing bank and the target bank (18,000 in duels, 11,000 with four players). Cargo at sea earns nothing. Ties earn no win bonus. Average four scores per tier, counting unfinished and unplayed matches as zero. The final score is the mean of the three tier scores divided by 100.

See the [opponent strategies and calibration](../../benchmarks/halite/README.md).

| Match | Seed | Players | Tier | Full-credit bank | Reference bank |
|---:|---:|---:|---:|---:|---:|
| 1 | 101 | 2 | 3 | 18000 | 19652 |
| 2 | 101 | 2 | 4 | 18000 | 18020 |
| 3 | 101 | 2 | 5 | 18000 | 18147 |
| 4 | 111 | 4 | 3 | 11000 | 15803 |
| 5 | 111 | 4 | 4 | 11000 | 13249 |
| 6 | 111 | 4 | 5 | 11000 | 11731 |
| 7 | 103 | 2 | 3 | 18000 | 20653 |
| 8 | 103 | 2 | 4 | 18000 | 18683 |
| 9 | 103 | 2 | 5 | 18000 | 18724 |
| 10 | 113 | 4 | 3 | 11000 | 14715 |
| 11 | 113 | 4 | 4 | 11000 | 12684 |
| 12 | 113 | 4 | 5 | 11000 | 11117 |
