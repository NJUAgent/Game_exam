# PRISMHORN

This suite uses continuous waves of [PRISMHORN by Core Systems Asset Factory](https://github.com/onefreeman1337/prismhorn-js13k). The [browser release](https://csaf.itch.io/prismhorn) uses the same fan of light. The sun drifts, so keeping one band on a target can sweep another across a neighbouring object. GROW can strengthen the very blight the player is trying to remove. Flaring amplifies all three bands and consumes vigour.

## External dependency and licence

The game is [MIT licensed](https://github.com/onefreeman1337/prismhorn-js13k/blob/40791ac9895486bedf8d0ab09104828d2421d83d/Product_Release/LICENSE.txt), copyright 2026 Core Systems Asset Factory. During simulator construction, `runtime_files.py` downloads the [pinned source archive](https://github.com/onefreeman1337/prismhorn-js13k/tree/40791ac9895486bedf8d0ab09104828d2421d83d) from GitHub codeload and verifies its SHA-256 before reading any member. The installer keeps only the unmodified release script and its licence notice. The driver checks both digests again before launching Node. No game source, artwork or audio is bundled with the benchmark. A failed download or checksum mismatch is a setup failure.

Docker prepares this dependency. To run on the host, install Node.js 18 or later and the packages in `requirements.txt`. From this directory, populate a dedicated external cache and keep the variable set when running tests.

```sh
export PRISMHORN_PATH="$HOME/.cache/prismhorn"
python runtime_files.py "$PRISMHORN_PATH"
```

## Native execution

Each episode starts a fresh process with empty in-memory browser storage. The bridge uses the author's headless test interface to enter the valley, step the native simulation and read state. It dispatches keyboard events to the original handlers. Canvas operations are inert, but the native backdrop routine runs so that its random draws occur in their original order. The game seeds each valley internally by wave number. Benchmark seed 42 controls the separate random draws for silent flare effects. There are no state edits, practice runs or saved upgrades.

One decision advances 15 native ticks at 60 Hz. A tap releases the directional keys after tick three. Fan width and flare keys stay down for the full decision. The native floating-point countdown crosses zero one tick after 35 seconds, so the first wave ends on tick 2101. After clearing a wave, the player can use the Prism to make purchases and press Enter to continue. Upgrades and cash persist within the run. The next wave refills vigour and resets the horn and targets. Every wave lasts three seconds longer than its predecessor. Each run closes when the target number of waves clears or a budget expires.

## Scoring

Earn 20% for the fraction of target waves cleared with at least one active Light payout each. Earn 80% for total active Light divided by the target, capped at 100% of this component. Active Light comes from blooms, blights and forged geodes. Automatic wave bonuses count only as spending money. Purchases never reduce your score.

This excludes passive timer bonuses because the clock can advance without meaningful play. For example, in the two-wave exam a first wave earning 165 active Light gives 0.10 for the clear and 0.24 for Light. The combined score remains 0.34 after shopping. Full credit requires the target earnings and productive clears of all target waves.

The verifier checks the recorded moves and purchases. It reconciles the native clocks, flare duration, purchases, band order, award ranges, bonus amounts and final balances. The log records [flare ticks, blooms, blights, gross Light gained] on play turns and a shop key or idle marker between waves. It does not reconstruct the beam geometry.

## Observations and recording

The agent receives rounded meter readings and geometry, visible objects, running totals, the current objective and the shop options when the shop is open. Health readings saturate at the original maximum like the visible bars. Future spawn locations, offscreen arrivals, generator state and native debug controls are excluded. Fingerprints include the input history.

The recording is an independent diagram made entirely from those observations. A triangle marks the horn, a dashed box outlines its travel limits, green rosettes mark blooms and diamonds mark blights. Arcs show bloom growth and the short bars show blight health. One frame is recorded before play and one per decision. Playback runs at six frames per second.

## Standard evaluation

Version 3.0.0 averages the primary metric `score` across [five independent exams](../../tasks/prismhorn/README.md) with one to five waves. Rewards are changes in score. The success flag indicates full credit. The standard timer includes model planning and interaction. Image preparation and verification fall outside the agent budget.

Run `bash game_first_exam/tests/benchmarks/prismhorn/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all five wins, a losing control and recordings without a model call.
