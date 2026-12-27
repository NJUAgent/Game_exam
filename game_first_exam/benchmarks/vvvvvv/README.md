# VVVVVV

Terry Cavanagh · custom local Make & Play build of VVVVVV 2.3.6. The input bridge reads native positions, contacts, deaths and inventory. All six .vvvvvv rooms are original. Game data comes from the user's read-only official Make & Play data.zip. The source and assets remain subject to the upstream licenses.

[Upstream game and terms](https://thelettervsixtim.es/makeandplay/)

Set RCB_VVVVVV_DATA to the absolute path of your official Make & Play data.zip. The simulator reads the archive from a local image. The downloadable game assets and modified executable are for local use.

## Local preparation

After setting `RCB_VVVVVV_DATA`, run `python scripts/prepare_local_assets.py vvvvvv` from the repository root before starting Harbor. This verifies the exact files in `local-assets.json` and loads a digest-pinned image into the local Docker store. The simulator build reads that image without mounting a host directory at runtime. Neither the controller nor the verifier receives the assets. Do not push, export or share the local asset image, derived simulator images or their build cache. Re-run preparation after clearing Docker's image store.

## Scenarios

- Switchback uses a lower return corridor lined with spikes.
- Gauntlet uses three guards on three shelves with a 94-decision budget.
- Pendulum. Cross three shelves patrolled by 12 moving guards. Descend through the two offset shafts.
- Relay. Traverse four spike-lined passages and three turns while 14 guards patrol the corridors.
- Undertow. Start at the upper right. Pass 14 guards and reverse direction three times in uneven spike corridors.
- Needle. Climb and descend five narrow shafts in turn. Time the crossing of 14 horizontal patrols and reach the upper-right trinket.

Moving guards run on the native engine clock. The initial velocity counters are zero, so a first observation after an action reveals the patrols in motion. Each room uses a fresh process, a fixed layout and a 600-second agent budget.

## Controls and scoring

Each action holds a horizontal direction for two native frames. A flip is pressed on the first frame and released on the second. Gravity reverses when the player is in contact with the relevant surface. Momentum continues after release. Tiles are 8 by 8 pixels, in row-major order: # solid, . empty, ^ and v spikes. Pixel positions use top-left origin. Velocity, ground/roof contact counters (positive = in contact), gravity (0 down, 1 up), goal position and moving entities [x,y,w,h,vx,vy] are observed every decision. The native engine checks hazards and trinkets after each frame.

Cross the nine gates in order and collect the trinket. Each gate earns 0.1 once. The trinket earns the final 0.1 only after all nine gates. Dying or collecting a trinket ends play. On death or budget exhaustion you keep earned credit.

The observation lists inclusive gate rectangles in order as [left, top, right, bottom] in pixels. The native position [x,y] must enter the next rectangle alive on either frame of an action. passed counts gates, progress is the score from 0 to 1, and reward is the increment. Stop when done.

The benchmark overlays gates without changing native physics. Each route has equal weight. Primary metric `progress` is separate from the binary `win` flag. The verifier checks the ordered gate frame history against the elapsed steps. In replays, the yellow rectangle marks the next gate.

## Verify locally

With the project Harbor environment active and Docker running, execute `bash game_first_exam/tests/benchmarks/vvvvvv/verify_harbor.command` from the repository root. The command checks all wins and the failure control and validates the recordings.

The official data archive used for these scores has SHA-256 `c767809594f6472da9f56136e76657e38640d584164a46112250ac6293ecc0ea`. Set `RCB_VVVVVV_DATA` before running the command.

## Difficulty progression

See the [ordered tasks and replays](../../tasks/vvvvvv/README.md). Each task is evaluated independently.
