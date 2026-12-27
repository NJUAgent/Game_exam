# Sushi Paws

Five seeded 75-second rounds vary the conveyor, bonuses and rival choices. Each allows 150 seconds for the agent to play using the public client.

Your final place earns 50, 20, 10 or 0 points for first through fourth. Add your percentage of all four scores, capped at 50 points. For example, second with a 25% share earns 45/100. Before the round ends, only the share counts, multiplied by elapsed ticks divided by 4501. You must eat at least one scoring dish to earn any points, even if a random bonus awards points.

Each row contributes equally. The primary metric is `round_score` on a 0–1 scale. Step rewards are changes in that metric. Full credit sets both win and success.

| Exam | Starting conditions | Seed | Decisions | Seconds | Reference |
|---|---|---:|---:|---:|---|
| 1. [snack](sushipaws-snack-i01-standard/) | Play a full round against all three rivals on seed 43. | 43 | 301 | 150 | [Full score](../../../docs/demos/sushipaws/snack-win.mp4) |
| 2. [chain](sushipaws-chain-i01-standard/) | Play a full round against all three rivals on seed 44. | 44 | 301 | 150 | [Full score](../../../docs/demos/sushipaws/chain-win.mp4) |
| 3. [podium](sushipaws-podium-i01-standard/) | Play a full round against all three rivals on seed 45. | 45 | 301 | 150 | [Full score](../../../docs/demos/sushipaws/podium-win.mp4) |
| 4. [champion](sushipaws-champion-i01-standard/) | Play a full round against all three rivals on seed 46. | 46 | 301 | 150 | [Full score](../../../docs/demos/sushipaws/champion-win.mp4) |
| 5. [perfect](sushipaws-perfect-i01-standard/) | Play a full round against all three rivals on seed 42. | 42 | 301 | 150 | [Full score](../../../docs/demos/sushipaws/perfect-win.mp4) |

[Zero-score control](../../../docs/demos/sushipaws/snack-loss.mp4) · [Engine and setup](../../benchmarks/sushipaws/README.md)
