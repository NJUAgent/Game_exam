# xx142-b2.exe

Each native level is one independent exam. Exit contact earns 1 and every other valid result earns 0. The progression score adds the points for cleared levels in original order (2, 4, 6, 8, 12, 16, 22 and 30), up to 100. The standard Harbor mean still reports the fraction of levels cleared. A failed level never blocks another.

| Exam | Goal | Points | Decisions | Seconds | Reference |
|---|---|---:|---:|---:|---|
| 1. [echo](xx142-echo-i01-standard/) | Reach the exit of native level 0. | 2 | 780 | 240 | [Win](../../../docs/demos/xx142/echo-win.mp4) |
| 2. [fork](xx142-fork-i01-standard/) | Reach the exit of native level 1. | 4 | 1820 | 240 | [Win](../../../docs/demos/xx142/fork-win.mp4) |
| 3. [parity](xx142-parity-i01-standard/) | Reach the exit of native level 2. | 6 | 520 | 120 | [Win](../../../docs/demos/xx142/parity-win.mp4) |
| 4. [passage](xx142-passage-i01-standard/) | Reach the exit of native level 3. | 8 | 1040 | 110 | [Win](../../../docs/demos/xx142/passage-win.mp4) |
| 5. [toggles](xx142-toggles-i01-standard/) | Reach the exit of native level 4. | 12 | 520 | 100 | [Win](../../../docs/demos/xx142/toggles-win.mp4) |
| 6. [relay](xx142-relay-i01-standard/) | Reach the exit of native level 5. | 16 | 1300 | 95 | [Win](../../../docs/demos/xx142/relay-win.mp4) |
| 7. [rings](xx142-rings-i01-standard/) | Reach the exit of native level 6. | 22 | 1300 | 90 | [Win](../../../docs/demos/xx142/rings-win.mp4) |
| 8. [core](xx142-core-i01-standard/) | Reach the exit of native level 7. | 30 | 1040 | 90 | [Win](../../../docs/demos/xx142/core-win.mp4) |

[Loss control](../../../docs/demos/xx142/echo-loss.mp4) · [Engine and setup](../../benchmarks/xx142/README.md)

## Progression score

Run the following command at the repository root with one complete GameRecords summary or one summary per level. Supply exactly one valid trial per level, all from the same model and frozen tasks.

```sh
python3 game_first_exam/tests/benchmarks/xx142/progression.py jobs/JOB_NAME/game-report/summary.json
```

The versioned calculator (`xx142-progression/1`) reports points per level, total points, clears and clear rate. It reads the original summaries without overwriting them. The last two levels account for 52 points. The weights prioritize later levels and were chosen after the initial calibration run. Level order does not imply measured difficulty. Report both metrics when comparing agents.
