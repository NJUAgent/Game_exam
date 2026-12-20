# Fish Fillets NG

Six new rooms use the original C++ puzzle engine from [Fish Fillets NG](https://fillets.sourceforge.net/). Debian Bookworm provides [the patched source 1.0.1-4](https://sources.debian.org/src/fillets-ng/1.0.1-4/) and data package 1.0.1-1.1 at image build time. No original assets are in the repository. The game and C++ bridge are GPL-2.0-or-later. See the upstream source and Debian copyright files for individual credits and license terms.

## Native behavior and adaptations

The adapter converts each custom room into calls to the game's Lua level API. The small and large fish use the native fish models, original dimensions and escape goals. The unchanged engine owns orientation, obstruction, pushing strength, gravity, leaving the board and death. The bridge runs after loading a level, uses Room::makeMove for each replay symbol, then settles Room::beginFall and Room::finishRound until stable before querying Room::isSolved and Room::isSolvable. A rejected input consumes one decision. The engine's strict rules are on. The board is fixed by family and has no random layout. The seed identifies the single frozen instance.

The interactive menu, undo, dialogue and animations are omitted. Observations and replay diagrams reflect the live collision cells. The first two exams teach steering and alignment. The last four add falling cargo, unequal strength, fish ordering and restricted turning space. Each safe escape is worth half a point and counts even if the companion later dies. Death or both escapes end the game. The suite score is the mean of six normalized scores multiplied by 100.

## Verification

The [task index](../../tasks/fillets/README.md) lists each objective and budget. Run `bash game_first_exam/tests/benchmarks/fillets/verify_harbor.command` from a Harbor 0.23.0 environment to exercise all reference routes and a losing control with live recordings.
