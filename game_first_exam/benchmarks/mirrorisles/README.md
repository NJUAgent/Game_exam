# Mirror Isles

Alan Hazelden · Mirror Isles rules, gist 219a7db6511dad557b84, revision 67dfb1d7cfef36e4b76d116364ebba6048b0e9d4. The publisher's 2025-12-16 PuzzleScript engine runs unchanged in Node. The exam selects one map from the pinned LEVELS section or supplies one of three custom scenarios. The numbered maps stay in the upstream source. The selector replaces level numbers with equivalent water cells to omit the digit-triggered tutorial message. The spectator shows the actual occupied cells.

[Upstream game and terms](https://alan.draknek.org/games/puzzlescript/mirrors.php)

## Numbered islands

The coding agent writes and runs a program against GameClient. Each of the 22 playable upstream islands starts independently. The early islands use mirror movement and water crossings. Later islands add shared movement, multiple goals and reflectable crates. A * marks a reflectable crate and c its reflection. A crate entering water forms a bridge marked =.

Each island has a separate move limit. The limit rounds 145% of the verified route length plus 12 decisions up to a multiple of five. Every episode has a 600-second agent time budget. [The task list](../../tasks/mirrorisles/README.md) includes the moves and the three original exam scenarios.

## Custom scenarios

### causeway

The two partitioned rooms share movement and swap commands. Cover all four goals with all players simultaneously, managing blockers, movable mirrors and diverging reflections.

### foundry

Coordinate both partitioned rooms, push crates and align reflected players to occupy all seven goals at once. A reflectable crate can swap to its reflected position.

### lagoon

Use the two mirrors to reach across the water and occupy both targets simultaneously.

## Interface

Rows of cells are shown from top to bottom. P is a player, r a reflection, o a goal, _ water, # a wall, ~ a pushable crate, and . land. A cell can contain multiple symbols. Up, left, down and right move every player together. A mirror can be pushed one tile onto open land. Mirrors face up-left (/), up-right (backslash), down-left (backtick) or down-right (apostrophe). A ray arriving from one of the two indicated sides leaves toward the other, traveling the same distance on each side. Swap moves players to all valid reflections together. If a player reflection lies in water the swap is blocked. Crates can fill a water tile. No undo or reset. Use the literal lowercase action names in spec().

One point requires full native completion before the budget. Every family has equal weight.

## Verify locally

With the project Harbor environment active and Docker running, execute `bash game_first_exam/tests/benchmarks/mirrorisles/verify_harbor.command` from the repository root. The command checks all wins and the failure control and validates the recordings.
