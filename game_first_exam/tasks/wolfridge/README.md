# Wolf Ridge Snowboard

Ride until native game over or the 650-decision safety limit. Recoverable crashes cost health and play continues. Reaching either target never ends a run. Score = 0.45 × min(distance / distance target, 1) + 0.55 × min(points / points target, 1). The native points include distance, ten points per coin and banked tricks. The game keeps earned score after the last crash. Public cutoffs use the same formula on the last state recorded by the simulator. The five deterministic courses have equal weight.

| Exam | Seed | Distance target | Points target | Seconds | Reference distance / points | Replay |
|---|---:|---:|---:|---:|---:|---|
| 1. [landing](wolfridge-landing-i01-standard/) | 46 | 3,000 | 36,000 | 210 | 3,082 / 37,636 | [Run](../../../docs/demos/wolfridge/landing-win.mp4) |
| 2. [ridge](wolfridge-ridge-i01-standard/) | 43 | 3,750 | 40,000 | 195 | 4,378 / 40,745 | [Run](../../../docs/demos/wolfridge/ridge-win.mp4) |
| 3. [forest](wolfridge-forest-i01-standard/) | 54 | 3,950 | 53,500 | 180 | 3,988 / 54,461 | [Run](../../../docs/demos/wolfridge/forest-win.mp4) |
| 4. [summit](wolfridge-summit-i01-standard/) | 51 | 4,200 | 61,000 | 165 | 4,260 / 61,803 | [Run](../../../docs/demos/wolfridge/summit-win.mp4) |
| 5. [traverse](wolfridge-traverse-i01-standard/) | 42 | 5,000 | 64,000 | 150 | 5,063 / 64,315 | [Run](../../../docs/demos/wolfridge/traverse-win.mp4) |

[Zero-action control](../../../docs/demos/wolfridge/landing-loss.mp4) · [Engine and setup](../../benchmarks/wolfridge/README.md)
