# Push Back

Guide at least one green particle to the exit. Each of the [12 exams](../../tasks/fluidpush/README.md) starts on a different original board. The suite score is the number of wins divided by 12. Ties stay tied. There is no speed bonus or credit for getting closer.

## Game and controls

[The published game](https://play.js13kgames.com/push-back/) bundles its levels, JavaScript and GLSL shaders into one page. [runtime_files.py](runtime_files.py) fetches that page during the image build and checks SHA-256 `51fab11d5c862aa26b9f7166ece235ac3df36791c5b267fe8ae1a6e9c02574f2`. The simulator checks the same file offline when it starts. Seed 42 identifies the task. The page selects each board by number through `loadLevel` and uses no seed argument.

[flow.py](flow.py) executes the page in QuickJS and maps its WebGL calls to software GLES. [host.js](host.js) supplies the canvas, callback and pointer state expected by this release. The game draws its own frames and checks the green channel every four frames. The bridge passes back exactly the samples with green strictly greater than red and blue. The page sets its win and end flags. [metric_rules.py](metric_rules.py) also checks the recorded contact and win flags and rejects inconsistent results.

The coding agent uses the standard Python client and receives text containing sample positions, the goal and a coarse terrain map. This gives exact coordinates without the browser menus, hints or overlays. Video is for the spectator. The first observation follows four frames with no drag. Each action holds one drag vector for four frames or waits four frames. A virtual drag may cross a canvas edge without a mouse-leave event. The simulation pauses while the controller plans. Boards 1–11 allow 420 actions in 360 seconds each. Board 12 allows 700 in 600 seconds. Planning and service latency count against the clock.

## Reference solutions

The reference programs use the same public client as the participant. They replay the opening drags, then use visible water or key positions to correct for differences in the current. On `cove`, the program checks how many green samples survived the first bend. On `reef`, it checks whether the yellow key has reached the turn and follows the keys through the barriers if it is behind. The [verification record](VALIDATION.md) lists the seven corrected boards and the step counts on both platforms.

## Reproduction

The simulator and test images pin Mesa 22.3.6, LLVM 15.0.6 and QuickJS 1.19.4. The renderer uses llvmpipe with one worker, 128-bit vectors and an SSE2 ceiling on x86. The previous host-selected x86 path moved particles before the first observation on arc, bay, cove, delta, inlet, rapids, shoal and strait. The fix preserves the original openings and their full hashes.

Use **the same CPU architecture and image** for all runs in a comparison, including replays. The initial hashes agree on linux/amd64 and linux/arm64, but later floating-point calculations can diverge. In a replay of the same bay route, both runs won, on action 96 for amd64 and 97 for arm64.

Run both tests on each architecture. The first compares each opening with its frozen hash twice. The second drives all 12 reference programs through the HTTP client and checks the terminal result, independent grade, action log, frame count and losing control. Repeat with `platform=linux/arm64` for the other platform.

```bash
platform=linux/amd64
docker build --platform "$platform" -f game_first_exam/tests/envs/fluidpush.Dockerfile -t pushback-test .
docker run --rm --platform "$platform" --network none -v "$PWD:/repo:ro" pushback-test \
    python -B game_first_exam/tests/test_fluidpush.py NativeTests.test_opening NativeTests.test_oracles_and_control -v
```

To compare a recorded episode with the release, set `TRIAL_DATA` to its absolute data directory containing `final.json` and `episode.jsonl`. [replay_release.py](../../tests/benchmarks/fluidpush/replay_release.py) sends mouse events to the page and returns complete RGBA data to its own win check. It compares the opening, every state hash and reward, and the terminal outcome. This checks the input and pixel bridge on the same GLES runtime. It does not test a browser GPU.

```bash
docker run --rm --platform "$platform" --network none -v "$PWD:/repo:ro" -v "$TRIAL_DATA:/trial:ro" \
    pushback-test python -B game_first_exam/tests/benchmarks/fluidpush/replay_release.py /trial
```

For the full reference suite and a losing control, run `bash game_first_exam/tests/benchmarks/fluidpush/verify_harbor.command` with Harbor 0.31.0 and Docker.
