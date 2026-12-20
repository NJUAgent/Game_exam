# LunarLander · 20 flight tests

Fly one independent episode per task. The first four focus on descent. The next four introduce initial tilt, sideways motion and recovery. Later flights combine gravity changes, gusts, approach accuracy and fuel budgets. The landing must settle before the decision budget runs out. The 600-second agent time budget is separate.

| No. | Task | Seed | Decisions | Gravity | Wind / turbulence | Full-credit checks after a safe landing |
|---:|---|---:|---:|---:|---|---|
| 1 | [calm](lunarlander-calm-i01-standard/) | 4 | 1000 | -10 | 0 / 0 | return ≥ 200 |
| 2 | [glide](lunarlander-glide-i01-standard/) | 12 | 660 | -9 | 0 / 0 | return ≥ 220, absolute final offset ≤ 0.18 |
| 3 | [descent](lunarlander-descent-i01-standard/) | 6 | 630 | -10 | 0 / 0 | return ≥ 235, absolute final offset ≤ 0.15 |
| 4 | [drift](lunarlander-drift-i01-standard/) | 42 | 600 | -10 | 0 / 0 | return ≥ 240, absolute final offset ≤ 0.12 |
| 5 | [starboard](lunarlander-starboard-i01-standard/) | 9 | 370 | -10 | 0 / 0 | return ≥ 305, absolute final offset ≤ 0.05, approach speed ≤ 0.16, absolute approach tilt ≤ 0.13 |
| 6 | [port](lunarlander-port-i01-standard/) | 5 | 220 | -10 | 0 / 0 | return ≥ 250, absolute final offset ≤ 0.012, approach speed ≤ 0.18, absolute approach tilt ≤ 0.03, fuel used ≤ 780 |
| 7 | [pitch](lunarlander-pitch-i01-standard/) | 15 | 220 | -9.5 | 0 / 0 | return ≥ 270, absolute final offset ≤ 0.035, approach speed ≤ 0.16, absolute approach tilt ≤ 0.07, fuel used ≤ 700 |
| 8 | [dive](lunarlander-dive-i01-standard/) | 23 | 350 | -10 | 0 / 0 | return ≥ 285, absolute final offset ≤ 0.025, approach speed ≤ 0.14, absolute approach tilt ≤ 0.13 |
| 9 | [breeze](lunarlander-breeze-i01-standard/) | 17 | 435 | -8 | 6 / 0.5 | return ≥ 285, absolute final offset ≤ 0.02, approach speed ≤ 0.17, absolute approach tilt ≤ 0.24 |
| 10 | [gusts](lunarlander-gusts-i01-standard/) | 4 | 390 | -10 | 15 / 1.5 | return ≥ 240, absolute final offset ≤ 0.06, approach speed ≤ 0.32, absolute approach tilt ≤ 0.23 |
| 11 | [heavy](lunarlander-heavy-i01-standard/) | 28 | 320 | -11.5 | 10 / 1 | return ≥ 270, absolute final offset ≤ 0.06, approach speed ≤ 0.25, absolute approach tilt ≤ 0.12 |
| 12 | [turbulence](lunarlander-turbulence-i01-standard/) | 31 | 420 | -9 | 18 / 2 | return ≥ 250, absolute final offset ≤ 0.1, approach speed ≤ 0.25, absolute approach tilt ≤ 0.16 |
| 13 | [reserve](lunarlander-reserve-i01-standard/) | 19 | 260 | -10 | 0 / 0 | return ≥ 235, absolute final offset ≤ 0.03, approach speed ≤ 0.15, absolute approach tilt ≤ 0.08, fuel used ≤ 980 |
| 14 | [centerline](lunarlander-centerline-i01-standard/) | 35 | 345 | -9 | 10 / 1 | return ≥ 275, absolute final offset ≤ 0.065, approach speed ≤ 0.2, absolute approach tilt ≤ 0.1, fuel used ≤ 1360 |
| 15 | [soft](lunarlander-soft-i01-standard/) | 45 | 380 | -10 | 11 / 1 | return ≥ 260, absolute final offset ≤ 0.065, approach speed ≤ 0.15, absolute approach tilt ≤ 0.25, fuel used ≤ 1020 |
| 16 | [precision](lunarlander-precision-i01-standard/) | 8 | 360 | -10 | 15 / 1.5 | return ≥ 280, absolute final offset ≤ 0.075, fuel used ≤ 630 |
| 17 | [approach](lunarlander-approach-i01-standard/) | 46 | 340 | -11 | 13 / 1.4 | return ≥ 285, absolute final offset ≤ 0.055, approach speed ≤ 0.18, absolute approach tilt ≤ 0.18, fuel used ≤ 1480 |
| 18 | [crosswind](lunarlander-crosswind-i01-standard/) | 21 | 315 | -9.5 | 17 / 1.7 | return ≥ 290, absolute final offset ≤ 0.05, approach speed ≤ 0.22, absolute approach tilt ≤ 0.32, fuel used ≤ 1230 |
| 19 | [squall](lunarlander-squall-i01-standard/) | 8 | 295 | -11.3 | 18 / 1.9 | return ≥ 290, absolute final offset ≤ 0.045, approach speed ≤ 0.45, absolute approach tilt ≤ 0.12, fuel used ≤ 760 |
| 20 | [finale](lunarlander-finale-i01-standard/) | 15 | 270 | -10 | 20 / 2 | return ≥ 255, absolute final offset ≤ 0.08, approach speed ≤ 0.18, absolute approach tilt ≤ 0.16, fuel used ≤ 925 |

[Engine and scoring](../../benchmarks/lunarlander/README.md) · [Calm flight](../../../docs/demos/lunarlander/calm-win.mp4) · [Gusts reference route](lunarlander-gusts-i01-standard/solution/route.json) · [Precision](../../../docs/demos/lunarlander/precision-win.mp4) · [Loss](../../../docs/demos/lunarlander/calm-loss.mp4)

The suite uses the mean of the 20 landing scores. Each family has one seed. Fixed openings test reproducibility.
