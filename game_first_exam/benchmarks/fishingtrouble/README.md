# Fishing Trouble

These exams use [Fishing Trouble by Jefvel](https://jefvel.itch.io/fishing-trouble), a single-player fishing game made for Ludum Dare 48. Each run starts in Normal mode with an empty purse and basic equipment. Early exams cover casting and landing fish. Later exams combine timing, depth control, species selection, budgeting and purchases over several days.

## Engine and attribution

The simulator downloads the author's [public HTML5 build](https://html-classic.itch.zone/html/3712461/game.js) at image build time. The release includes the gameplay code and CastleDB tables. The [project page](https://jefvel.itch.io/fishing-trouble) credits Jefvel and lists the code under the [MIT license](https://opensource.org/license/mit) and assets under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [Haxe source repository](https://github.com/jefvel/ld48) includes development changes outside this release. The benchmark pins the browser build itself and distributes no upstream script, artwork or audio files in this repository. All spectator graphics are original diagrams drawn from telemetry.

`runtime_files.py` verifies the SHA-256 digest both at download and at simulator startup. A cold build needs access to the release. A missing or changed dependency is a setup error. For standalone testing, install Node.js 18 or later and the Python dependencies in `requirements.txt`, then run these commands from the benchmark directory.

```sh
export FISHINGTROUBLE_PATH="$HOME/.cache/fishingtrouble"
python runtime_files.py "$FISHINGTROUBLE_PATH"
```

## Headless execution

`driver.mjs` replaces the browser startup call in memory. It loads the embedded data tables, substitutes inert resource loaders for graphics and audio, and attaches the actual PlayState to a 640 by 360 scene. Starting with a fresh play state skips the menu. The scene retains native entity registration and keyboard events. The driver calls the original state update followed by the entity update at 60 Hz. This preserves native acceleration, drag, depth limits, fish spawning, catches, boost timing, arrow queues, sale prices and shop transactions. A deterministic random stream replaces Math.random before starting the day. The recording is a side view with a moving camera, the current gauge or arrow queue, and a live objective panel.

Every action presses and releases the selected keys. Inputs span 12 ticks in the casting phase, 24 while diving and 6 while matching arrows or shopping, using the phase immediately after keydown. Diagonal input outside a dive uses its vertical component only. Automatic reeling and the transition to the shop run until the next decision point. The hook can drift beyond its nominal camera and line limits. Positions and simulated timers are rounded to three decimals, with peak hook depth recorded in whole pixels. Nearby fish and mines are visible over a band extending 340 pixels above the hook and 540 below. A running input hash distinguishes equal-looking trajectories.

## Scoring

Each expedition scores up to 55 points for cumulative revenue, 20 for distinct species landed and 25 for gold spent on permanent gear. Scale each component linearly from zero to its target and cap it separately. Divide the sum by 100. The five expeditions have equal weight.

These are independent shortened versions of the 30-day debt challenge. The final shop remains open for gear purchases. A full score there ends the exam. Starting a new expedition beyond the day limit closes the run with the current score. A budget cutoff keeps partial credit. Each transition rewards the difference in score.

| Exam | Days | Earned | Species | Invested | Reference actions |
|---|---:|---:|---:|---:|---:|
| landing | 1 | 25 | 1 | 20 | 36 |
| tackle | 2 | 65 | 2 | 63 | 91 |
| shoal | 3 | 175 | 2 | 163 | 186 |
| deepwater | 4 | 310 | 3 | 283 | 303 |
| eel | 5 | 455 | 3 | 420 | 416 |

Boost collisions pay partial gold immediately. Only successful arrow sequences add to landed fish. The verifier compares each species total with the number of fish sold or still on board. It applies each day's hook multiplier and per-fish rounding, adds immediate gold and checks the balance against cumulative equipment costs. It also checks the longest streak, elapsed ticks, date, phase, termination, reward and exam thresholds. The agent cannot see the daily sales log.

## Standard evaluation

Each of the [five exams](../../tasks/fishingtrouble/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes one fifth of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/fishingtrouble/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all five wins, a losing control and recordings without a model call.
