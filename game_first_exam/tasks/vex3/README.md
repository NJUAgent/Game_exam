# Vex 3 · Single-life challenges

Write a controller that reads RGB frames and sends key presses. Each act is an independent single-life challenge. The first four tasks cover sections of different acts. The finale requires a full Act 1 clear. Progress is an ordered sum of milestone points divided by 100. The benchmark averages the five act scores equally. Harbor success is binary and requires every milestone.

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

Death ends the episode without erasing prior points. The budget is 1,500 actions per act. Each action advances up to four 16 ms intervals. The game runs locally in Chromium. The coding agent submits enumerated combinations of arrow keys using the shared GameClient. It sees screenshots only. Neither native coordinates nor checkpoint records are returned.

## Timing and scoring

The browser opens the original HTML halfway between two virtual animation frames. It waits for each Phaser asset batch to finish before advancing virtual time. The page runs its own physics at 30 Hz. The simulator leaves the Phaser accumulator untouched. Initial contact with the floor sets the start of each challenge. Holding right for three 64 ms actions in Act 1 at seed 42 reaches x = 361.85 on both the native page and the task.

Every direction also supports a 16 ms tap for fine timing. The standard actions and their `tap_` versions both cost one submission. Neither changes physics. Short commands can end between physics updates.

The GameWorld API exposes the checkpoint count as its raw score. GameWorld calculates its own progress from the level and checkpoint count. The exam instead assigns a normalized score to an ordered set of native samples for comparable partial credit across sections. Act 1 requires the native exit. For Acts 3–6 the final milestone ends a section before the full exit. The isolated verifier checks ordered timestamps, native checkpoint and position conditions, and the sum of rewards. Section completion and death are evaluation stops. Only the page's own terminal flag produces a native end.

[Act 1 recording](../../../docs/demos/vex3/act-one-clear.mp4) · [Missed jump](../../../docs/demos/vex3/missed-jump.mp4) · [GameWorld source and rights](https://github.com/gameworld-project/GameWorld-Games/tree/e5ddb16df85b91a1d17bb0577621cc7c5e65d738/benchmark/30_vex-3)

```sh
harbor run --game-suite vex3 --standard -a oracle
python game_first_exam/tests/benchmarks/vex3/missed_jump/run_harbor.py
```
