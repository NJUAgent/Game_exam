# Vex 3

Each coding agent writes a controller from RGB frames and key actions. Each act is an independent single-life challenge. The first four tasks cover sections of different acts. The finale requires a full Act 1 clear. Progress is an ordered sum of milestone points divided by 100. The benchmark averages the five act scores equally. Harbor success is binary and requires every milestone.

| Stage | Task | Native level | Objective | Solution |
|---:|---|---:|---|---|
| 1 | [conveyors](vex3-conveyors-i01-standard/) | 4 | Cross both speed belts in Act 4. | [Reference](vex3-conveyors-i01-standard/solution/) |
| 2 | [tower-flags](vex3-tower-flags-i01-standard/) | 6 | Activate both opening flags on the right in Act 6. | [Reference](vex3-tower-flags-i01-standard/solution/) |
| 3 | [wall-climb](vex3-wall-climb-i01-standard/) | 3 | Climb the opening shaft in Act 3. | [Reference](vex3-wall-climb-i01-standard/solution/) |
| 4 | [saw-pillars](vex3-saw-pillars-i01-standard/) | 5 | Ascend the three pillars beyond the spawn in Act 5. | [Reference](vex3-saw-pillars-i01-standard/solution/) |
| 5 | [act-one](vex3-act-one-i01-standard/) | 1 | Finish Act 1 without dying. | [Reference](vex3-act-one-i01-standard/solution/) |

- Act 4. Collect 15 points for reaching the far end of the upper belt, 30 for a safe landing on the lower belt and 55 for running left on the lower belt past the first 55 pixels of the return lane (world x at most 640).
- Act 6. Collect 20 points at the flag on the starting floor and 80 at the next flag on top of the right-hand tower.
- Act 3. Collect 20 points for climbing above half the shaft, 30 for activating the first flag and 50 for standing on its left ledge.
- Act 5. Collect 20, 30 and 50 points for successive safe landings. The third landing must activate the pillar flag.
- Act 1. Collect 10, 10, 15 and 15 points at the four checkpoints and another 50 for reaching the exit.

Death ends the episode without erasing prior points. The budget is 1,500 actions per act. No milestone can be scored twice. A landing requires a grounded state and zero vertical speed. Each action advances up to four 16 ms ticks. The verifier checks milestone evidence from the simulator.

[Act 1 recording](../../../docs/demos/vex3/act-one-clear.mp4) · [Missed jump](../../../docs/demos/vex3/missed-jump.mp4) · [GameWorld source and rights](https://github.com/gameworld-project/GameWorld-Games/tree/e5ddb16df85b91a1d17bb0577621cc7c5e65d738/benchmark/30_vex-3)

```sh
harbor run --game-suite vex3 --standard -a oracle
python game_first_exam/tests/benchmarks/vex3/missed_jump/run_harbor.py
```
