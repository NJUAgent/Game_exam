# Shattered Pixel Dungeon · Static scouting

This single-floor variant measures route planning with partial visibility. The hero flies and the actor scheduler is paused. Enemies, hunger, combat and ground traps pose no risk. The symbolic map uses native field of view. You are graded only on sampling distinct piles and reaching the stairs, independent of campaign survival.

See the [native integration](../../benchmarks/shattered/README.md) for scoring, verification and limitations.

| Exam | Objective | Decisions | Seconds | Reference decisions |
|---|---|---:|---:|---:|
| 1. [drain](shattered-drain-i01-standard/) | Explore floor 3 and reach the down stairs. | 31 | 155 | 13 |
| 2. [reservoir](shattered-reservoir-i01-standard/) | Collect loot at one floor location and reach the down stairs on floor 4. | 39 | 170 | 31 |
| 3. [stockade](shattered-stockade-i01-standard/) | Collect loot at 2 distinct floor locations and reach the down stairs on floor 7. | 35 | 80 | 31 |
| 4. [cells](shattered-cells-i01-standard/) | Collect loot at 3 distinct floor locations and reach the down stairs on floor 6. | 49 | 70 | 46 |
| 5. [ruins](shattered-ruins-i01-standard/) | Collect loot at 4 distinct floor locations and reach the down stairs on floor 16. | 54 | 60 | 51 |
| 6. [caverns](shattered-caverns-i01-standard/) | Collect loot at 5 distinct floor locations and reach the down stairs on floor 12. | 73 | 55 | 71 |
