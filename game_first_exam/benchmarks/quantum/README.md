# Quantum Game with Photons · Fixed sockets

These 32 authored boards test optical routing with a known set of components. Only the listed sockets are editable. The free placement, inventory and drag controls of the original game are unavailable. This narrows the solution space. The symbolic grid exposes all socket positions. Original photon transport and detector checks decide each board, and the Exam counts completed boards.

The benchmark evaluates [the original 2016 game](https://v2016.quantumgame.io/) on 32 newly authored optical boards. Each board starts with an empty set of editable sockets and fixed optics. The agent reads a symbolic grid and rotates or inserts elements at these positions. The [task index](../../tasks/quantum/README.md) lists the eight independent exams and recordings.

## Native calculation

The headless engine uses [stared/quantum-game, revision 531710c7b2eff76f61ea2afc036398abf4741b34](https://github.com/stared/quantum-game/tree/531710c7b2eff76f61ea2afc036398abf4741b34), under the [upstream MIT license](UPSTREAM-LICENSE). The retained source modules are js/{const,print,simulation,winning_status}.js and js/tensor/{tensor,direction,polarization,full}.js. They use flat ES module imports, a local implementation of the collection helpers in place of Lodash, and the original 1000 iteration limit from js/config.js. WinningStatus also retains the propagated rays for the schematic replay. The original tile tensors drive optical transport, superposition and absorption. The engine runs with Node.js 18 or newer, offline.

The adapter passes the complete configuration to WinningStatus.run() and compareToObjectives(1, detectorCount). These calculate probabilities over all paths. A random click flag used for web animations has no effect on their values or the exam. Each detector must receive more than 1% of total input probability, all detectors together more than 99%, and exclusion cells together less than 1%. The verifier checks these conditions independently on each recorded pass. A solved map stays visible until the next fire action advances to the next board. Each of four boards earns 0.25 when solved. Progress survives the decision or time limit. The task ends on the fourth pass.

## Changes for this evaluation

The fixed sockets replace free positioning and the browser inventory. Individual commands cycle the available mirror, splitter or glass settings, or fire one pulse. All sockets start empty and can return to empty. The agent sees the current board and the latest pulse result only. Maps cannot be skipped or restarted. No browser art, game levels or native sound assets are bundled. The replay is a schematic drawn from the state and the native propagation trace.

## Standard evaluation

Version 4.0.0 regroups the 19 previous boards and adds 13 boards. Each of the eight exams has four levels and its own time and action limits. The mean of their primary scores, multiplied by 100, gives the suite percentage. The success flag records completion of all four levels. The primary metric determines the score. Scores from the previous binary version are not directly comparable.

| Exam | Objective | Decisions | Seconds | Reference steps |
|---|---|---:|---:|---:|
| 1. primer | Steer a single beam through progressively longer mirror paths. | 42 | 180 | 19 |
| 2. branch | Split one beam between two or three detectors. | 56 | 100 | 20 |
| 3. phases | Balance interferometer arms with glass and recombine the paths. | 84 | 60 | 30 |
| 4. cascade | Combine phase shifts and branching into several detectors. | 88 | 55 | 40 |
| 5. routing | Route the recombined beam through folded output paths. | 80 | 48 | 41 |
| 6. precision | Feed three or four outputs with a tighter edit budget. | 70 | 42 | 45 |
| 7. resonance | Resolve dense splitter networks and a first coupled interferometer. | 68 | 38 | 48 |
| 8. coupled | Pass light through two coupled interferometers and feed all outputs. | 80 | 35 | 66 |

Run `bash game_first_exam/tests/benchmarks/quantum/verify_harbor.command` with the project Harbor environment active and Docker running. It verifies all eight reference runs, a losing control and their recordings without a model call.

## Comparing the photon solver with upstream

Run `python game_first_exam/tests/benchmarks/quantum/compare_native.py SOURCE.tar.gz LODASH.tgz` with the GitHub source archive for revision `531710c7b2eff76f61ea2afc036398abf4741b34` and the Lodash package named in its lockfile. The offline test checks both digests and uses the original Tile, Simulation and WinningStatus classes. It rewrites module paths for Node and stubs browser URL and sound access.

It checks 32 opening grids, 480 seeded configurations, 253 intermediate edits and 32 successful final layouts. The integration and upstream solver must agree on each propagation state, measurement, detector probability, mine probability, outcome and visible ray segment. This checks optical behavior on identical grids. The authored layouts, restricted edits, 0.25 reward per cleared board and policy stop after four passes are specific to this variant.
