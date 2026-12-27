# Driftline validation for the GPU and native HUD profile

Use the [benchmark protocol](../../../benchmarks/driftline/README.md) for the observation, scoring, clock and isolation boundaries. Use separate leaderboards for the previous chase view, software-rendered v1 and GPU v2.

## Independent engine comparison

Run from the Game Exam root with Python 3.12, Node 22.23.4 and the Driftline adapter test dependencies. The reference uses a fresh Git archive of [Driftline v0.7.2](https://github.com/bborbe/driftline/tree/efeedc54cfc58c968c4d9ada6fef8aacdbcb690f) and never imports the adapter or its native copy. The Node resolution hook only resolves extensionless TypeScript imports.

```sh
python game_first_exam/tests/benchmarks/driftline/compare_upstream.py /path/to/driftline
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
bash game_first_exam/tests/run.sh driftline
python game_first_exam/tests/test_game_harbor.py
python game_first_exam/tests/test_game_offline.py
```

Use the test environments specified by CI for each command. Both deterministic tasks use seed 0. The test checks all 21 vendored files byte for byte. Starting at GO after the native countdown, it compares the entire car state, wheel contact, passed gates, respawn events, finish time and medal on every step. The engine has no per-step reward. The adapter returns zero. The benchmark computes partial credit separately.

| Input | Crossover | Showcase |
|---|---|---|
| Fixed controller output | 5,329 ticks, 53,290 ms, 4 gates | 8,225 ticks, 82,250 ms, 7 gates |
| Recovery at tick 901 then 790 actions | 1,691 ticks, 1 respawn | 1,691 ticks, 2 respawns |
| No input | 18,000 ticks, no finish | 18,000 ticks, no finish |

All 52,936 transitions plus the six initial states matched on Linux x86-64. During idle runs only the benchmark terminates at its time budget. The reference does not synthesize a native timeout. These comparisons cover dynamics. Different graphics drivers can produce different pixels. Browser checks sampled both courses at ticks 0, 1, 9, 100, 600, 1,300 and finish. Native UI, pace ghost, camera and geometry are used. The fixed resolution, graphics preset, browser, on-demand rendering and driver observation budget are documented in the benchmark protocol.

## Browser and GPU checks

The adapter test image sets `DRIFTLINE_TEST_RENDERER=swiftshader` for CPU-only CI. Only the test module reads that variable. Its test subclass runs the real browser scene and verifies the SwiftShader renderer. Production requires NVIDIA hardware. The tests also verify that the production check rejects SwiftShader and disabled WebGL, that the public PNG decodes to the driver's RGB pixels and that repeated reads share one capture per tick.

```sh
docker build -f game_first_exam/tests/envs/driftline.Dockerfile -t game-tests:driftline .
docker run --rm --network none -v "$PWD:/repo:ro" game-tests:driftline bash game_first_exam/tests/run.sh driftline
```

For a hardware check, use the prepared simulator image for either course as `SIM_IMAGE` and the assigned NVIDIA index as `GPU`. The tests load the checked-out adapter and both courses from the read-only mount. The separate Harbor run below uses the packaged code.

```sh
docker run --rm --init --network none --gpus "device=$GPU" \
  --cpus 2 --memory 2g --pids-limit 256 \
  -e NVIDIA_DRIVER_CAPABILITIES=graphics,compute,utility \
  -e VK_ICD_FILENAMES=/etc/vulkan/icd.d/nvidia_icd.json \
  -e VK_DRIVER_FILES=/etc/vulkan/icd.d/nvidia_icd.json \
  -e __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json \
  -v "$PWD:/bench:ro" -w /bench "$SIM_IMAGE" bash game_first_exam/tests/run.sh driftline
```

On each course, request a GO image from the public client, then make 60 five-tick steps. Check tick 300, 61 captures and an NVIDIA renderer in the private simulator log. Verify that the monitor and simulator see the assigned card and that `observe.gpu_memory_gb` is positive during rendering. The 1 GiB simulator VRAM declaration is observational. The agent and independent verifier have no GPU. A frozen action sequence needs no browser, so an oracle run alone cannot exercise this path.

## Coding interface controls

Both tasks require the same coding entry. With the public client, check observe, a one-step update, stale tick rejection, reset, upload and finalization. Collect once into a fresh directory and run the separate verifier against the resulting evidence. A second official start must fail. Compare these controls with the native adapter tests. This table records application-level runs outside Harbor, without any model.

| Submission | Crossover | Showcase | Two-track result |
|---|---|---|---|
| Frozen oracle actions | 100%, 1,600 video frames | 100%, 2,469 frames | 100%, 135,540 ms |
| QuickJS recovery and deliberate policy failure at 1,700 completed steps | 13.7127%, 511 frames | 13.1302%, 511 frames | 13.4215%, 360,000 ms |
| None | No launch, 0% | No launch, 0% | 0%, 360,000 ms |

Progress is rounded here for display only. Count frames by decoding the full MP4. Check the trajectory digest in the recording and open the two independent offline HTML replays and a shared-timeline comparison for each course. The comparison uses these controls solely to test the viewer. Oracle and nop are excluded from the ranked model list.

For the separate end-to-end check use the two restricted `efe run` commands in the benchmark protocol and run `scripts/driftline_leaderboard.py` on the resulting jobs. Require Harbor 0.31.0, matching source and prepared task hashes, a complete GameRecords report, effective network isolation, sealed nonempty monitor samples and independent grading before using any result. No paid agent, model score or image publication is part of this test.
