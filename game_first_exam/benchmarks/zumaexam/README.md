# Zuma

[Browser release by Aakash Sarang](https://skyisaakash.github.io/Zuma/) · [Upstream project](https://github.com/SkyisAakash/Zuma)

The simulator fetches the published JavaScript bundle at build time, verifies its SHA-256 digest and checks it again at startup. The repository contains the adapter, scoring and schematic renderer. The original bundle and artwork are external. Local tests require Node.js and the Python requirements. Set `ZUMAEXAM_PATH` to an empty cache directory and run `python runtime_files.py "$ZUMAEXAM_PATH"` from here.

The bridge selects the published game constructor as the Webpack entry point, advances the native spawn timer and game loop at 60 Hz and sends clicks to the original input handler. It simulates 900 frames before handing control to the agent, so all 30 marbles have entered the course. Sound and the browser UI are omitted. Each decision advances 45 frames or ends when the engine stops. Aim is quantized to five-degree increments.

The game has one spiral. The fifteen exams use different fixed color streams on that same course. Nine target progressively shorter chains and a minimum match size. The last six require a native clear. Reference solutions were found by searching legal click sequences. The spectator draws colored markers at native positions along with the loaded and upcoming colors at center. The thin circle is an aiming guide.

## Standard evaluation

Each of the [15 exams](../../tasks/zumaexam/README.md) starts independently with seed 42. Finish within both the action and time limits to earn 1 point. Otherwise the score is 0. Each exam contributes 1/15 of the suite score. The time limit starts when the agent session begins. The simulator also checks time from its first observation or action. Agent setup, image build and post-run verification are outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/zumaexam/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all 15 wins, a losing control and recordings without a model call.
