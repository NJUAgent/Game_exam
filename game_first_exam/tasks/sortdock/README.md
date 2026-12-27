# Backorder Storehouse

Use the mouse to look around and select parcels in the 3D warehouse. Deliver each parcel to the correct country in the order shown. The game allows 120 seconds of simulated play. Each task has a separate 600-second wall-clock budget. Completing all deliveries at or above the target earns 1. Other outcomes earn 0. The benchmark reports the mean across all 12 tasks.

| Exam | Level | Seed | Parcels | Minimum score | Reference inputs |
|---|---:|---:|---:|---:|---|
| 1. [inbound](sortdock-inbound-i01-standard/) | 1 | 46 | 4 | 60 | [16 actions](sortdock-inbound-i01-standard/solution/route.json) |
| 2. [parcel](sortdock-parcel-i01-standard/) | 2 | 92 | 8 | 150 | [36 actions](sortdock-parcel-i01-standard/solution/route.json) |
| 3. [queue](sortdock-queue-i01-standard/) | 3 | 138 | 12 | 240 | [54 actions](sortdock-queue-i01-standard/solution/route.json) |
| 4. [customs](sortdock-customs-i01-standard/) | 4 | 184 | 16 | 320 | [70 actions](sortdock-customs-i01-standard/solution/route.json) |
| 5. [freight](sortdock-freight-i01-standard/) | 5 | 230 | 20 | 400 | [94 actions](sortdock-freight-i01-standard/solution/route.json) |
| 6. [transfer](sortdock-transfer-i01-standard/) | 6 | 276 | 24 | 480 | [114 actions](sortdock-transfer-i01-standard/solution/route.json) |
| 7. [rush](sortdock-rush-i01-standard/) | 7 | 322 | 28 | 560 | [126 actions](sortdock-rush-i01-standard/solution/route.json) |
| 8. [terminal](sortdock-terminal-i01-standard/) | 8 | 368 | 32 | 640 | [152 actions](sortdock-terminal-i01-standard/solution/route.json) |
| 9. [warehouse](sortdock-warehouse-i01-standard/) | 9 | 414 | 36 | 720 | [168 actions](sortdock-warehouse-i01-standard/solution/route.json) |
| 10. [nightshift](sortdock-nightshift-i01-standard/) | 9 | 460 | 36 | 720 | [168 actions](sortdock-nightshift-i01-standard/solution/route.json) |
| 11. [airbridge](sortdock-airbridge-i01-standard/) | 9 | 506 | 36 | 720 | [168 actions](sortdock-airbridge-i01-standard/solution/route.json) |
| 12. [lastcall](sortdock-lastcall-i01-standard/) | 9 | 552 | 36 | 720 | [168 actions](sortdock-lastcall-i01-standard/solution/route.json) |

[Engine, controls and replay instructions](../../benchmarks/sortdock/README.md) · [Loss control](../../tests/benchmarks/sortdock/loss.py)
