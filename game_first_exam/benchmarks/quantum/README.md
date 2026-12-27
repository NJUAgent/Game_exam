# Quantum Game with Photons

The [original game](https://v2016.quantumgame.io/) uses light and interference to solve optical puzzles. The [32 authored boards](../../tasks/quantum/README.md) keep their fixed elements and initial component counts. Every empty cell accepts any available component. Inventory counts replace suggested positions, so players can discover other layouts.

## Editor and observation

The coding agent reads the active grid, fixed cells, remaining stock, progress and the latest pulse through the public GameClient. The adapter translates a stock drag, board drag, return, rotation or pulse into one text command. For example, `place mirror 2 0`, `rotate 2 0`, `move 2 0 3 0` and `return 3 0` place, turn, move and put away one mirror. The game waits between calls. The session clock includes planning, requests and tool use.

The headless editor follows the effects of the original drag and click handlers on cells and stock. Every placement begins at rotation zero. Mirrors and splitters have four settings, separated by 45 degrees. Glass has one. Dragging a piece onto itself rotates it. A drop outside the board returns it to stock. Occupied cells reject drops and fixed components cannot move. The game grid and inventory are exact symbolic readings. Coordinates describe the destination cell directly and avoid pointer aiming. The recording shows the current board and ray trace schematically. Browser animations, sound and pointer travel are omitted.

The first five decision budgets and all time limits are unchanged. The last three exams allow 100, 105 and 132 decisions respectively because the initial horizontal placement and each 45-degree turn now cost separate commands. Reference routes take 31, 33, 50, 70, 73, 80, 85 and 118 decisions in task order.

## Native calculation

The headless engine uses [stared/quantum-game, revision 531710c7b2eff76f61ea2afc036398abf4741b34](https://github.com/stared/quantum-game/tree/531710c7b2eff76f61ea2afc036398abf4741b34), under the [upstream MIT license](UPSTREAM-LICENSE). The retained source modules are js/{const,print,simulation,winning_status}.js and js/tensor/{tensor,direction,polarization,full}.js. They use flat ES module imports, a local implementation of the collection helpers in place of Lodash, and the original 1000 iteration limit from js/config.js. WinningStatus also retains the propagated rays for the schematic replay. The original tile tensors drive optical transport, superposition and absorption. The engine runs with Node.js 18 or newer, offline.

The adapter passes the complete configuration to WinningStatus.run() and compareToObjectives(1, detectorCount). These calculate probabilities over all paths. A random click flag used for web animations has no effect on their values or the exam. Each detector must receive more than 1% of total input probability, all detectors together more than 99%, and exclusion cells together less than 1%. The verifier checks these conditions independently on each recorded pass. A solved map stays visible until the next fire action advances to the next board. Each of four boards earns 0.25 when solved. Progress survives the decision or time limit. The task ends on the fourth pass.

## Scoring

A pulse computes all paths synchronously. Each cleared board earns 0.25 once. A step limit or time limit retains credit already earned. The fourth pass ends the task. The eight family scores carry equal weight. For repeated runs, average within each family first. Equal scores share rank.

## Reproduction

Run `python game_first_exam/tests/test_quantum.py -v` with the benchmark dependencies installed. Run `bash game_first_exam/tests/benchmarks/quantum/verify_harbor.command` in the project Harbor environment to check the eight public-client solutions, a losing control and recordings.

For a direct upstream check, run `python game_first_exam/tests/benchmarks/quantum/compare_native.py SOURCE.tar.gz LODASH.tgz` using the GitHub source archive at the pinned commit and its lockfile version of Lodash. Both digests are checked. The test adapts import paths and supplies browser-free event, SVG and sound hooks. It drives the upstream stock factory, drag callbacks, tile rotation and optical solver independently of the Python editor.

The comparison covers 32 opening grids, 480 seeded placement and editing actions, 484 reference edits and 32 successful layouts. It checks stock counts, cells, orientation and frozen status at each step, then compares the propagation history, measurement history, detector probabilities, mine probability, visible ray segments and verdict. It covers the effects of player commands on the board. Pixel rendering and pointer trajectories are outside this comparison.
