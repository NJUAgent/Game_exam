# Runekeeper

Draw on the original 800 × 1100 game canvas. The browser recognizes each stroke, including failed attempts. The native endless game counts defeated monsters. This Exam ends when you meet both targets or health falls below the required minimum. Death also ends play.

The [published page](https://play.js13kgames.com/runekeeper/) is checked by SHA-256 in runtime_files.py. Chromium runs the original canvas renderer, mouse handlers, classifier, board, spawning, timer callbacks and combat. Sound is omitted. The seeded random stream includes the classifier's sampling. A 60 Hz simulation clock pauses between decisions. One stroke is dispatched as a burst of mouse events before 1–180 frames. The caller can send an empty stroke to wait. Each recording samples the canvas at decision boundaries.

The coding controller receives the canvas plus board coordinates, enemy health and charge, pickup attributes, the last recognition event, score and health. These numeric readings make the interface different from unaided visual play. The shared GameClient accepts a JSON string containing the mouse path and duration. There is no recognized-symbol shortcut.

Each of the [ten exams](../../tasks/runekeeper/README.md) has a fixed seed, action limit and wall clock. The reward is 1 on meeting both goals and 0 otherwise. Average all ten equally. The new stroke routes retain the score thresholds, health requirements and budgets. Handwriting changes subsequent encounters because the classifier consumes random numbers. Compare only runs on this version.

## Offline checks

Build the test image from the repository root. The build downloads the release and verifies its digest. Runtime tests use no external network.

```sh
docker build -t runekeeper-test -f game_first_exam/tests/envs/runekeeper.Dockerfile .
docker run --rm --network none -v "$PWD:/repo:ro" runekeeper-test bash game_first_exam/tests/run.sh runekeeper
docker run --rm --network none -v "$PWD:/repo:ro" runekeeper-test python game_first_exam/tests/benchmarks/runekeeper/compare_native.py
```

The comparison independently replays the same mouse points on the release page and through the adapter. It checks the opening, each recognition result, board, score, health, reward and stop condition. The HTTP tests also exercise rejection, expiry, a losing control and grading.
