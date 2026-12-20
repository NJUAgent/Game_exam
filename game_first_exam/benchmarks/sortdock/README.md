# Backorder Storehouse

The image fetches the [browser release](https://play.js13kgames.com/backorder-storehouse/) and checks its SHA-256 digest. For local tests, install Node and the Python requirements, set SORTDOCK_PATH to an empty directory and run `python runtime_files.py "$SORTDOCK_PATH"` from this directory.

The bridge runs the original parcel generation, level setup, selection, dock handlers and timer with fixed random streams. A minimal event and attribute host replaces A-Frame, disables sound and lets the agent focus a rack directly instead of navigating in VR. Replays use a schematic rack and queue view.

## Exam progression

Levels 1 and 2 retain the native first-in, first-out rule. The agent sees one rack and a four-order preview. Only the first order can ship. Level 3 introduces the adapter's scheduling variant with all locations shown on the manifest.

Levels 4 through 9 and three additional level 9 scenarios require a **rack survey**. The first observation shows rack 0. Only the focused rack's six labels and slots are visible at once. Agents can inspect racks in any order. When all racks have been visited, selecting rack 0 starts dispatch. Before this transition the order list stays hidden, picking and dock clicks are inert, and the native timer is paused. Survey actions consume decisions and wall-clock time. After the survey the manifest contains labels and timing windows only. Remembered locations can be verified by returning to a rack.

## Dispatch

The adapter promotes a requested order from the first four remaining labels to the front for one native dock click. The native handler checks its ID, label and country, modifies the score and consumes a successful order. A rejection restores the original queue. Other orders keep their relative order.

Dispatch actions start at 1. The native clock advances by one second per live action until the final delivery, which stops it immediately. Actual rack changes count toward the movement limit. Selecting the current rack can be used to wait. A held parcel stays in hand while changing racks, so the next pickup rack can be reached before dispatch. A timing or movement violation permanently rules out success, even if the player earns the maximum native score.

- Level 4 adds inclusive dispatch windows. Level 5 adds a minimum separation between successive uses of each country dock.
- From level 6, at most two consecutive deliveries may originate on the same rack. Moving or waiting between pickups does not reset this count.
- From level 8, specified pairs of consecutive deliveries require a minimum cleanup interval. These pairs are directional and the interval is measured between dispatch actions.
- The three extra scenarios add scheduled closures.

## Reference routes and verification

Reference routes inspect the six racks before dispatch in every survey scenario. The scheduler tracks the first four remaining labels, the current rack, the previous dock and rack streak, switch usage and dock availability. It considers picking each available parcel and waiting until dispatch is permitted. It prunes missed deadlines and routes exceeding the switch limit. Reference files contain public actions only.

The verifier checks the survey history, the native outcome, the ordered dispatch log and the published bounds. It tracks feasible rack positions and switch counts at each dispatch, including movement while carrying a parcel. It also checks that the remaining actions can account for any wrong dock clicks, which require a parcel in hand. Tests cover survey privacy, time accounting, rejected orders, rack changes before dispatch, repeated pickups, timing boundaries and a perfect native score that exceeds the movement limit.

## Standard evaluation

Version 6.0.0 sets the agent deadlines to 202 / 194 / 100 / 48 / 43 / 41 / 39 / 37 / 35 / 33 / 31 / 29 seconds in exam order. The simulator retains the same challenges, initial states, action caps and win conditions. Wall-clock deadlines include planning, model latency and tool calls. Allow for machine and network differences when comparing results.

Each of the [12 exams](../../tasks/sortdock/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/12 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/sortdock/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 12 wins, a losing control and recordings without a model call.
