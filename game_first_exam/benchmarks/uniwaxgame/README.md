# Uniwax · Single islands with fixed inventory

The [js13kGames 2026 release](https://play.js13kgames.com/uniwax/) supplies the islands, starting positions, movement, items, barriers, Shadow and end conditions. The build checks the original page against SHA-256 `af8fd0e1dcba1015b0a6196dc9f0b56b352d753670152f7e12d585cfa468a602`. After build the simulator runs offline.

## Differences from campaign play

Each of the [eight exams](../../tasks/uniwaxgame/README.md) is an independent `fixed-inventory-v1` variant. A fresh campaign gives the following starter items before any carried cards.

| Island | Fresh campaign item | Exam items |
|---|---|---|
| 4 | 1 · Unicorn Dash | 12 and 1 |
| 5 | 5 · Void Rift | 12 and 1 |
| 6 | 6 · Seal Circle | 12 and 1 |
| 8 | 13 · Holy Shield | 12 and 1 |
| 9 | 12 · Meteor Dash | 12 and 1 |
| 10 | 14 · Thief Horn | 12 and 1 |
| 11 | 12 · Meteor Dash | 12 and 1 |
| 12 | 2 · Stardust Teleport | 12 and 1 |

The original page offers a card after a win for use on the next island. A selection deducts one heart if available and updates the campaign save. This is a between-island choice. Tests start with no previous save, replace the starter and any carry with Meteor Dash and Unicorn Dash, and stop at the island result. This keeps every attempt independent and tests route planning with the same two jumps. It changes the routes available and removes the tactical options of displaced starter items.

The numeric board exposes the Shadow's position and all cells, including cells obscured by fog in islands 10–12 and the hidden opponent on island 11. The controller can plan with that information. It receives no internal random state, future actions or campaign save. The replay is a schematic view.

## Controls and grading

All tasks use `coding`. A program uses the shared `GameClient` to read structured hex coordinates, choose a destination or item, or request `wait` or `undo`. The simulator runs the original JavaScript logic in Node, starting its random stream at 42. It processes the page's pending animation frames without display delays. The game pauses between commands while the wall clock continues.

The native B key restores the previous turn, including the Shadow's response and any spent item. The page does not rewind its random stream or allow undo after the result. Every accepted command costs a decision, including undo or an unavailable destination. An unavailable command leaves play unchanged. Only `wait` deliberately yields a turn to the Shadow. Each exam scores 1 for a native win within the decision and time limits, otherwise 0. Hearts and stars do not affect that score. Each exam has weight 1/8.

## Verification

To test locally, install Node and the Python requirements. Set `UNIWAXGAME_PATH` to an empty directory and run `python runtime_files.py "$UNIWAXGAME_PATH"` from this directory. From the repository root, run `python game_first_exam/tests/test_uniwaxgame.py`.

The test runs the complete pinned page with canvas drawing and audio disabled, using its mouse, keyboard and animation callbacks. For each island it checks ordinary turns against the fresh starter, then checks the fixed inventory against the page with the same two items. It verifies the public board, legal targets, outcome, item restoration, card carry after a win, logged rewards and video frame count. Run `bash game_first_exam/tests/benchmarks/uniwaxgame/verify_harbor.command` with Harbor and Docker for the eight reference wins and the losing control.
