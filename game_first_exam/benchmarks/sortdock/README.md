# Backorder Storehouse

[Backorder Storehouse](https://play.js13kgames.com/backorder-storehouse/) is a 2019 js13kGames warehouse game. Each task loads the original HTML and A-Frame 0.9.2 in Chromium. The page generates 36 parcels, chooses orders without replacement and handles all aiming, movement, picking, penalties and deliveries. The [12 exams](../../tasks/sortdock/README.md) cover levels 1 through 9, with four seeds for the last level.

## Reproduction

The release is distributed as a webpage. [runtime_files.py](runtime_files.py) records the URLs and SHA-256 digests of the HTML, the original A-Frame bundle, and both Roboto MSDF resources. The simulator downloads and verifies them at build time. At runtime it fulfills only those four browser requests from verified local files. No game assets need to be installed in the agent container.

The harness sets the starting level before clicking Play. It gives the inline game script a seeded random stream during level generation. A-Frame's asynchronous object IDs use their own randomness so a difference in asset timing cannot change the packing list. After the original five-second countdown the harness restores ordinary browser randomness. Score, queue contents, geometry, collisions and timers are never set by the adapter.

This is the desktop view. WASD presses and left-button drags operate the original camera. A-Frame's mouse raycaster selects the hit object. There are no rack selectors or object-ID actions. Every step runs the browser for 64 ms. Time pauses between requests. The native 120-second clock allows at most 1,875 inputs. Harbor also limits wall time to 600 seconds. VR controller input and audio are outside this interface.

The player gets the 800 × 500 RGB view. The coding entry uses the standard GameClient so a program can inspect the pixels and submit a mouse or keyboard action. The release initially displays a “Bad country” overlay and “RGB 123” placeholder boxes before any shipment. These appear in the unmodified HTML on desktop. The initial score is zero and the hand is empty.

## Scoring

The first outstanding order must ship first. A correct shipment adds 20 points. Sending a held parcel out of order or to a wrong country costs 10 points, and the parcel stays in hand. The final shipment cancels the countdown. Expiry ends the level with the outstanding orders still unfilled.

Each step's reward is the native score change. The independent verifier checks every positive and negative dock event, the minimum number of inputs required between them, score, delivery count, remaining time and termination. A completed queue at or above the task's target earns 1. Any other outcome earns 0. The 12 task scores have equal weight. Equal means tie.

## Checking the release

For a local run, install the pinned Python requirements and the matching Playwright Chromium headless shell. From the repository root, run the following commands.

```sh
export SORTDOCK_PATH="$(mktemp -d)"
python3 game_first_exam/benchmarks/sortdock/runtime_files.py "$SORTDOCK_PATH"
python3 -m unittest discover -s game_first_exam/tests -p test_sortdock.py
python3 game_first_exam/tests/benchmarks/sortdock/compare_native.py inbound warehouse
```

The comparison opens a second, clean release page with matching launch settings. It applies the same physical inputs to both pages and compares the entire private snapshot, score change and end flag at every step. The inbound control sends the first parcel to the wrong dock three times before completing the orders. Its native score is 50 and it misses the target of 60.

With Docker and the project's Harbor environment ready, run `bash game_first_exam/tests/benchmarks/sortdock/verify_harbor.command`. It exercises the reference sequences and the losing control, then checks the final results and live recordings.
