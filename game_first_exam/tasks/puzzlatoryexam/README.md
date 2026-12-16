# PUZZLATORY

Each exam has one fixed instance. The full objective earns 1, any other valid outcome earns 0. All 8 scores have equal weight.

| Exam | Goal | Decisions | Seconds | Reference |
|---|---|---:|---:|---|
| 1. [stack](puzzlatoryexam-stack-i01-standard/) | Room 1 — Keep the left slot active and build a settled two-cube stack with centers at heights y=425 and 475 and horizontal separation below 45. | 24 | 190 | [Route](puzzlatoryexam-stack-i01-standard/solution/route.json) |
| 2. [ascent](puzzlatoryexam-ascent-i01-standard/) | Room 0 — Enter the open exit in the introductory room. Its script unlocks the exit at frame 200. | 28 | 165 | [Route](puzzlatoryexam-ascent-i01-standard/solution/route.json) |
| 3. [inversion](puzzlatoryexam-inversion-i01-standard/) | Room 16 — Visit the time inverter and trigger four or more gravity flips. | 16 | 150 | [Route](puzzlatoryexam-inversion-i01-standard/solution/route.json) |
| 4. [crossing](puzzlatoryexam-crossing-i01-standard/) | Room 19 — Visit both distinct time inverters, then reach the left side at x<=100. | 19 | 135 | [Route](puzzlatoryexam-crossing-i01-standard/solution/route.json) |
| 5. [delivery](puzzlatoryexam-delivery-i01-standard/) | Room 2 — Power the slot and enter the open exit. | 16 | 125 | [Route](puzzlatoryexam-delivery-i01-standard/solution/route.json) |
| 6. [timeline](puzzlatoryexam-timeline-i01-standard/) | Room 21 — Reverse time while carrying a cube so both you and the carried cube are inverted in time. | 26 | 115 | [Route](puzzlatoryexam-timeline-i01-standard/solution/route.json) |
| 7. [reversal](puzzlatoryexam-reversal-i01-standard/) | Room 6 — Open the exit using the time-inverted slot while you are reversed in time. | 28 | 100 | [Route](puzzlatoryexam-reversal-i01-standard/solution/route.json) |
| 8. [relay](puzzlatoryexam-relay-i01-standard/) | Room 16 — Visit the time inverter and trigger four or more gravity flips. Room 2 — Power the slot and enter the open exit. Room 6 — Open the exit using the time-inverted slot while you are reversed in time. | 38 | 90 | [Route](puzzlatoryexam-relay-i01-standard/solution/route.json) |

[Loss control](../../tests/benchmarks/puzzlatoryexam/loss.py) · [Engine and setup](../../benchmarks/puzzlatoryexam/README.md)
