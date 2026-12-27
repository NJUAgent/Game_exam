# Tank Maze Duel

## Original maps

Select `tankmaze` for the original four maps. Each of the three CPU tiers draws all four maps without replacement from a seeded shuffle. Each of the 12 matches carries equal weight. At the native finish your score is your points divided by the combined points. A 0–0 finish earns zero. For an unfinished match divide by the larger of 10 and the combined points. A 10–5 finish earns 2/3, a 5–10 loss earns 1/3 and stopping at 1–0 earns 1/10.

| Exam | Map | Opponent | Native seed | Decisions | Seconds | Reference |
|---|---|---|---:|---:|---:|---|
| 1. [debut](tankmaze-debut-i01-standard/) | Pinwheel | Rookie | 49 | 155 | 210 | [Win](../../../docs/demos/tankmaze/debut-win.mp4) |
| 2. [circuit](tankmaze-circuit-i01-standard/) | Bunkers | Rookie | 48 | 155 | 210 | [Win](../../../docs/demos/tankmaze/circuit-win.mp4) |
| 3. [corners](tankmaze-corners-i01-standard/) | Gauntlet | Rookie | 28 | 155 | 210 | [Win](../../../docs/demos/tankmaze/corners-win.mp4) |
| 4. [gates](tankmaze-gates-i01-standard/) | Crossroads | Rookie | 47 | 155 | 210 | [Win](../../../docs/demos/tankmaze/gates-win.mp4) |
| 5. [sprint](tankmaze-sprint-i01-standard/) | Gauntlet | Regular | 1 | 155 | 210 | [Win](../../../docs/demos/tankmaze/sprint-win.mp4) |
| 6. [escort](tankmaze-escort-i01-standard/) | Pinwheel | Regular | 64 | 155 | 210 | [Win](../../../docs/demos/tankmaze/escort-win.mp4) |
| 7. [patrol](tankmaze-patrol-i01-standard/) | Crossroads | Regular | 62 | 155 | 210 | [Win](../../../docs/demos/tankmaze/patrol-win.mp4) |
| 8. [rally](tankmaze-rally-i01-standard/) | Bunkers | Regular | 63 | 155 | 210 | [Win](../../../docs/demos/tankmaze/rally-win.mp4) |
| 9. [chase](tankmaze-chase-i01-standard/) | Bunkers | Veteran | 78 | 155 | 210 | [Win](../../../docs/demos/tankmaze/chase-win.mp4) |
| 10. [series](tankmaze-series-i01-standard/) | Gauntlet | Veteran | 1 | 155 | 210 | [Win](../../../docs/demos/tankmaze/series-win.mp4) |
| 11. [streak](tankmaze-streak-i01-standard/) | Pinwheel | Veteran | 79 | 155 | 210 | [Win](../../../docs/demos/tankmaze/streak-win.mp4) |
| 12. [champion](tankmaze-champion-i01-standard/) | Crossroads | Veteran | 77 | 155 | 210 | [Win](../../../docs/demos/tankmaze/champion-win.mp4) |

[Loss control](../../../docs/demos/tankmaze/debut-loss.mp4) · [Engine and setup](../../benchmarks/tankmaze/README.md)

## Expansion

These four custom maps run in the same simulator with the same three opponents. Select `tankmaze-expansion` to run the 12 extra matches. Each allows 155 actions and 210 seconds. Compute the mean of these 12 point shares separately from the original suite. Both scores use the same formula. The extra maps have their own geometry, mine placements and starting positions.

| Family | Map | Opponent | Gameplay seed | Reference steps | Reference route |
|---|---|---|---:|---:|---|
| [slalom-rookie](tankmaze-slalom-rookie-i01-standard/) | Slalom | Rookie | 101 | 120 | [Inputs](tankmaze-slalom-rookie-i01-standard/solution/route.json) |
| [viaduct-rookie](tankmaze-viaduct-rookie-i01-standard/) | Viaduct | Rookie | 102 | 60 | [Inputs](tankmaze-viaduct-rookie-i01-standard/solution/route.json) |
| [citadel-rookie](tankmaze-citadel-rookie-i01-standard/) | Citadel | Rookie | 103 | 60 | [Inputs](tankmaze-citadel-rookie-i01-standard/solution/route.json) |
| [fork-rookie](tankmaze-fork-rookie-i01-standard/) | Fork | Rookie | 104 | 90 | [Inputs](tankmaze-fork-rookie-i01-standard/solution/route.json) |
| [slalom-regular](tankmaze-slalom-regular-i01-standard/) | Slalom | Regular | 111 | 90 | [Inputs](tankmaze-slalom-regular-i01-standard/solution/route.json) |
| [viaduct-regular](tankmaze-viaduct-regular-i01-standard/) | Viaduct | Regular | 112 | 90 | [Inputs](tankmaze-viaduct-regular-i01-standard/solution/route.json) |
| [citadel-regular](tankmaze-citadel-regular-i01-standard/) | Citadel | Regular | 113 | 40 | [Inputs](tankmaze-citadel-regular-i01-standard/solution/route.json) |
| [fork-regular](tankmaze-fork-regular-i01-standard/) | Fork | Regular | 114 | 92 | [Inputs](tankmaze-fork-regular-i01-standard/solution/route.json) |
| [slalom-veteran](tankmaze-slalom-veteran-i01-standard/) | Slalom | Veteran | 121 | 80 | [Inputs](tankmaze-slalom-veteran-i01-standard/solution/route.json) |
| [viaduct-veteran](tankmaze-viaduct-veteran-i01-standard/) | Viaduct | Veteran | 122 | 50 | [Inputs](tankmaze-viaduct-veteran-i01-standard/solution/route.json) |
| [citadel-veteran](tankmaze-citadel-veteran-i01-standard/) | Citadel | Veteran | 123 | 50 | [Inputs](tankmaze-citadel-veteran-i01-standard/solution/route.json) |
| [fork-veteran](tankmaze-fork-veteran-i01-standard/) | Fork | Veteran | 124 | 70 | [Inputs](tankmaze-fork-veteran-i01-standard/solution/route.json) |
