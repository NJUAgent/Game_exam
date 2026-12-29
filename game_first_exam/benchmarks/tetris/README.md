# Tetris Gymnasium native integration

This change adds the native Tetris Gymnasium adapter, trusted schema, metric validation, files-only image and native/contract tests. Three frozen tasks and a suite now evaluate clearing at least 1, 4 and 10 lines.

## Reference and compatibility

The repository baseline is LAMDA-NeSy/Game_exam commit `7998e10f62811de00a0145ab90480a254a3fc827`. The integration uses the MIT-licensed [Max-We/Tetris-Gymnasium](https://github.com/Max-We/Tetris-Gymnasium) project and does not use an NES/Atari emulator or a ROM.

Version 0.2.1 is pinned because the single-reset profile used here has the same `step` dynamics, actions and rewards as 0.3.1 without making the unrelated JAX functional API a simulator dependency. Version 0.3.1 also changes repeated-reset handling and RGB observation-space metadata; this adapter does not claim those paths are identical. `SOURCE.json` records the upstream tag commit and official PyPI wheel digest.

| Area | Implementation |
|---|---|
| Execution | Harbor native agent, existing GameClient, shared runtime/server.py |
| Native backend | `gym.make("tetris_gymnasium/Tetris")`, one reset and one native step per accepted request |
| Board profile | Native 10×20 board, gravity enabled, four-piece queue, one-piece holder |
| Observation | Upstream `RgbObservation`: padded board, active piece, queue and holder; PNG transport |
| Actions | All eight native actions exposed as descriptive enum strings |
| Seeding | Native `reset(seed=...)`; seed 0 is rejected because upstream 0.2.1 treats it as unseeded |
| Reward | Native placement survival reward plus native quadratic line-clear score |
| Metrics | Total cleared lines, native return, rewarded placements and line-clear score |
| Completion | Native game-over terminates; frozen tasks have a 1000-action cap |

## Isolation and audit

Only `image_png_base64` is returned in adapter observations. The image is produced by the upstream RGB wrapper and contains information normally visible in Tetris: the board, active piece, next-piece queue and held piece. Exact arrays, active coordinates, random bag contents and RNG state stay inside the simulator and are used only by `fingerprint()` for audit integrity.

The three frozen Tasks use the common standard-mode main/sim/verifier boundary. Instances stay in sim/verifier; only the public client is exposed to main. Each Task has a reference action sequence. A separate no-network verifier grades the collected record, and the resource monitor is sealed before grading.

## Native semantics

Tetris Gymnasium has no native time-limit truncation. The episode terminates when a new tetromino cannot spawn. The frozen instances set the shared public `max_steps=1000` cap; reaching that cap remains a budget end rather than a native termination.

The primary metric profile is total native lines cleared. `target_lines` supplies a binary compatibility success label without changing native dynamics or ending the episode early. The adapter preserves each native reward increment and checks the pinned placement reward formula before recording it.

## Validation commands

```bash
python game_first_exam/tests/test_tetris_contract.py
python game_first_exam/tests/test_tetris_native.py
```

The native test requires the pinned Tetris Gymnasium environment and compares direct native calls with the adapter across seeds, all actions, observations, rewards, termination and read-only methods. Contract tests use a deterministic engine double to exercise the shared service and grader independently of the native environment dependency. Frozen references are additionally checked by `compare_frozen_tasks.py tetris`, including natural game-over continuation and valid failing policies.

## Sources

- https://github.com/Max-We/Tetris-Gymnasium/tree/0.2.1
- https://max-we.github.io/Tetris-Gymnasium/environments/tetris/
- https://max-we.github.io/Tetris-Gymnasium/utilities/wrappers/
- https://pypi.org/project/tetris-gymnasium/0.2.1/

Private metrics now include a five-bin rewarded-placement line histogram and terminal cleared lines. Independent grading cross-checks them against total lines, placement count and native quadratic rewards. Five-field historical records without this ledger are rejected and must be rerun.
