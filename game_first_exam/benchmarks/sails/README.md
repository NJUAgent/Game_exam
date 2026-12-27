# Sails

Navigate by the arrow, approach an island, open a shop and decide what to trade. The [12 independent voyages](../../tasks/sails/README.md) build from a first port call to the game's loan deadline. All 12 use the same release and start with 2000 cash, an empty hold and 900 seconds on the ship clock.

## Release and controls

The simulator runs the worker from the [published browser game](https://play.js13kgames.com/sails/). The release page has SHA-256 `4d42f134e7478a1e841bbcb792f3fc2d91f647741775e0983ec036c57e34813d`. The image build verifies it and the SHA-512 digests of `@napi-rs/canvas` 0.1.80 and its platform binary. The simulator needs no network at runtime.

`market.cjs` runs the full script in Node. One insertion retains read-only references to the active scene for observation. The worker generates the islands, shoals, ports, market supply and encounters. It processes steering, collisions, dialogue choices, quantity adjustments, confirmation, the debt check and the original drawing commands. Sparse markets and islands without ports stay in the voyage. For example, seed 42 offers Weapons and seed 46 has a shop with just one listing.

The harness maps each instance seed to the initial state of a 32-bit random sequence. Each draw updates the state to `(1664525 * state + 1013904223) mod 2^32` and divides by `2^32`. Rendering uses a 720 × 480 Canvas with a 60 Hz virtual animation clock. The opening story runs to the first interactive frame before the agent starts. The simulator delivers keyboard changes through the worker's existing message handler. Each decision holds a key combination for 1–300 frames and releases the keys. An extra 1800-frame wait helps reach the deadline. Quantity selection requires a fresh press per unit. The game clock pauses inside dialogues. Wall-clock time includes planning, calls and rendering.

## Agent and recording

The coding agent uses the shared Python client. A text command such as `wd:20` sets steering and acceleration together. The observation reports heading, relative positions of visible port and island centers, the visible direction arrow, local menu text, highlights, cash, cargo, clocks and progress counts. Numeric coordinates and heading offer more precision than visual estimation. There is no future map, destination lookup or access to unvisited inventories. The recording uses the original canvas sampled at decisions. The JPEG encoding, system fonts and text rasterization can differ from a browser. The agent does not receive the recording as input.

## Scoring

All conditions must hold at the end of a single decision. The first eleven exams use intermediate navigation and trading milestones. Admiral uses the game's own check for 10000 cash when the loan comes due. Settlement stops at the opening collection message, before the game deducts the debt or takes the ship. The native victory path can continue sailing after payment. This exam ends at the decision. Any completed objective earns 1 and all other outcomes earn 0. At the step limit the last action counts. Each family contributes 1/12 of the final score. Ties have equal scores.

The isolated verifier checks the sealed outcome. Starting with 2000 cash, it reconciles each market receipt against stock, unit price, cash and holdings, accounts for encounter changes, then checks the final balance, cargo, visit counts, clock, debt outcome and stop reason. Visits and encounter effects come from the simulator. The verifier does not simulate navigation again.

## Reproduction

From the repository root, the standard game tests run in the prepared Docker test image. For a local run with Node and the benchmark's Python requirements installed, set `SAILS_PATH` to a new directory and run

```sh
python game_first_exam/benchmarks/sails/runtime_files.py "$SAILS_PATH"
python game_first_exam/tests/test_sails.py -v
bash game_first_exam/tests/benchmarks/sails/verify_harbor.command
```

The release comparison runs a second worker from the untouched script with the same seeded random stream, key events, virtual clock and Canvas backend. It compares JPEG bytes on entry and after every tested action. Seeds 42, 45, 46, 47 and 48 replay the full reference routes including purchases, sales, two shops on one island and an inter-island crossing. Seven other seeds test the opening and steering. Across seeds 42–53 this covers 263 images over 10612 animation frames. The independent worker comparison tests the observation bridge, not rendering differences between browsers. The HTTP tests separately check all twelve full reference routes, a failing control, the verifier and the recording.
