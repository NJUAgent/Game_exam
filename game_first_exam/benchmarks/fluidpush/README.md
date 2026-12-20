# Push Back

[Game release](https://play.js13kgames.com/push-back/). The simulator fetches the published page and verifies its SHA-256. For standalone testing use the container environment with QuickJS and Mesa, set FLUIDPUSH_PATH to an empty directory, then run `python runtime_files.py "$FLUIDPUSH_PATH"`.

The bridge loads native levels and runs the original GLSL passes through software GLES with a 256-square viewport. It supplies the WebGL calls used by this release. Native green-pixel classification drives observations. The menu, hints and pointer overlays are omitted. Each action is a pointer drag lasting four frames. The observation includes a sampled wall mask, coloured objects and the original goal. The spectator displays the native GLES framebuffer.

Each of the [12 exams](../../tasks/fluidpush/README.md) loads one distinct original level with seed 42. A board scores 1 only for the original game's victory flag, checked against contact with the exit. No progress thresholds or intermediate checkpoints are graded. All other outcomes score 0. Average the 12 results. Boards 1–11 allow 420 decisions in 360 seconds and the final board allows 700 in 600 seconds, including the agent's planning and the simulator's response time.

Run `bash game_first_exam/tests/benchmarks/fluidpush/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 12 wins, a losing control and recordings without a model call.
