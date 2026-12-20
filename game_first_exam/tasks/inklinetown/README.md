# Inkline Town

Each island allows 270 decisions and 360 seconds of agent time. The annual targets are shared but the coasts and resources differ.

Average six annual scores. Each year awards up to 25 points for 50 residents, 20 for 15 fed homes, 15 for 35 approval, 20 for village rank and 20 for a cumulative number of completed crown deliveries equal to the year number. Each component scales proportionally from zero to its cap. Approval earns nothing in an empty town. A partial year counts in proportion to time elapsed while the town remains in play. A lost town keeps only completed years. Unplayed years contribute zero.

Each row contributes equally. The primary metric is `development` on a 0–1 scale. Step rewards are changes in that metric. Full credit sets both win and success.

| Exam | Starting conditions | Seed | Decisions | Seconds | Reference |
|---|---|---:|---:|---:|---|
| 1. [settlers](inklinetown-settlers-i01-standard/) | Govern island 42 for the entire 45-minute term. | 42 | 270 | 360 | [Full score](../../../docs/demos/inklinetown/settlers-win.mp4) |
| 2. [village](inklinetown-village-i01-standard/) | Govern island 68 for the entire 45-minute term. | 68 | 270 | 360 | [Full score](../../../docs/demos/inklinetown/village-win.mp4) |

[Zero-score control](../../../docs/demos/inklinetown/settlers-loss.mp4) · [Engine and setup](../../benchmarks/inklinetown/README.md)
