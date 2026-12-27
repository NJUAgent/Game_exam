# Curling Simulator

Choose a broom line, turn and weight, hold the charge, release the stone and sweep while it travels. The game runs its live 120 Hz loop. Each frame lasts 1/120 second of simulated time. You can request one frame at a time or hold a control for several frames.

The two shots are graded independently by the best medal earned across retries. No medal, bronze, silver and gold are worth 0, 1, 2 and 4 points. Each drill earns half the ratio of its points to its goal, capped at half the task score. Progress is retained at the limit. Average all 10 tasks and multiply by 100. [Engine and interface notes](../../benchmarks/curling/README.md)

| # | Mission | Objective | Seed | Moves | Seconds | Oracle moves |
|---|---|---|---:|---:|---:|---:|
| 1 | [button](curling-button-i01-standard/instruction.md) | Earn gold on draw-01 and gold on draw-02. Each drill allows up to 6 attempts. | 0 | 384 | 165 | 14 |
| 2 | [guard](curling-guard-i01-standard/instruction.md) | Earn gold on guard-01 and gold on draw-03. Each drill allows up to 4 attempts. | 0 | 256 | 145 | 14 |
| 3 | [corners](curling-corners-i01-standard/instruction.md) | Earn gold on guard-02 and gold on guard-03. Each drill allows up to 3 attempts. | 0 | 192 | 130 | 14 |
| 4 | [traffic](curling-traffic-i01-standard/instruction.md) | Earn gold on draw-04 and gold on draw-05. Each drill allows up to 2 attempts. | 0 | 128 | 80 | 14 |
| 5 | [removal](curling-removal-i01-standard/instruction.md) | Earn gold on takeout-01 and gold on takeout-03. Each drill allows one attempt. | 0 | 64 | 75 | 14 |
| 6 | [angles](curling-angles-i01-standard/instruction.md) | Earn gold on takeout-04 and gold on takeout-05. Each drill allows one attempt. | 0 | 64 | 70 | 14 |
| 7 | [freezes](curling-freezes-i01-standard/instruction.md) | Earn gold on freeze-01 and gold on freeze-03. Each drill allows one attempt. | 0 | 64 | 65 | 16 |
| 8 | [peels](curling-peels-i01-standard/instruction.md) | Earn silver on peel-01 and gold on peel-02. Each drill allows one attempt. | 0 | 64 | 60 | 14 |
| 9 | [rolls](curling-rolls-i01-standard/instruction.md) | Earn bronze on hit-roll-01 and gold on hit-roll-02. Each drill allows one attempt. | 0 | 64 | 55 | 14 |
| 10 | [final](curling-final-i01-standard/instruction.md) | Earn gold on freeze-02 and gold on takeout-02. Each drill allows one attempt. | 0 | 64 | 50 | 15 |
