# Cube Composer

David Peter's [Cube Composer](https://david-peter.de/cube-composer/) is a single-player puzzle about composing functions over columns of colored cubes. This suite runs the original compiled transformations against 32 authored levels. It replaces the browser controls with an action-stepped programming interface.

## Native code and provenance

- The [source revision](https://github.com/sharkdp/cube-composer/tree/83e5b66b05bd66b6ece56fd1b484f8cc73e136b1) documents the transformation rules in `src/Transformer.purs` and `src/Levels/Chapter0.purs` through `Chapter4.purs`.
- `upstream.cjs` contains the compiled transformer functions and transformation menus extracted from the publisher's [PureScript 0.11.6 build](https://david-peter.de/cube-composer/dist/main.js), SHA-256 `1d0fba559f402f1d72622435f260a9de43a2f4f5b62158b89fa3a087f42086e2`. See [the MIT notice](UPSTREAM-LICENSE). Original level data, frontend, artwork and tracking code are excluded.
- `list.cjs` supplies only the list, tuple, color and equality operations needed by the extracted functions. `engine.cjs` passes each wall through the selected compiled function. In a local comparison, all 26 menu entries across chapters 0–4 produced the same results as the publisher's bundle on 100 generated walls each. Two names share their behavior and some entries recur across chapters. The suite exposes 22 IDs.
- Node.js runs inside the simulator with no npm packages or game downloads. All levels are fixed. The Python spectator draws current and target walls from the same state used for scoring.

## Rules

Each wall is a list of bottom-to-top strings, from left to right. All current walls, targets and available operations for the active level are public. Each action applies one function to every current wall. The level advances only on simultaneous exact matches. Multiple walls, reusable menu operations drawn from several chapters, sequential advancement and decision limits are benchmark extensions. A breadth-first search over joint wall states checked reachability and the tight final budget.

The original program editor is restricted to append and undo. An undo on an empty program, selecting an inactive function, or producing a stack over 16 cubes tall costs one decision and leaves all walls unchanged. Completed levels cannot be revisited. A new level starts with a fresh program. The time and action budgets apply to the whole exam.

## Scoring

Each of four levels is worth one quarter. An unfinished level earns zero. A match earns 70% of its share plus 30% times the shortest possible program length divided by the final program length. Undo removes an edit from that length but still costs a decision. Progress survives the decision or time limit. Every completed level records its action number, target digest and final program length. The verifier checks these against the ordered targets, action counts and optimal lengths. An optimal program on every level gives the full score. For example, a four-edit program on a level solvable in two edits earns 0.2125 out of 0.25.

To check every minimum independently, run `node game_first_exam/tests/benchmarks/cubecomposer/optimal.cjs`. Its breadth-first search applies the native transformers to the complete set of walls. It verifies each reference route and searches all shorter lengths. It rejects outputs taller than 16 cubes, deduplicates equal states and skips walls with fewer columns than their targets because no operation can add columns. It also checks each single-wall shortcut in triple and precision. An undo cannot shorten a minimal path because it removes the last edit.

## Standard evaluation

Version 4.1.0 replaces the starting walls and operation menus of the eight levels in triple and precision. Each wall alone admits a shorter solution than the minimum for all walls together. These tasks take their own `environment/sim/levels.json` into the simulator. The other six tasks use the original file from the pinned engine image. The target digests, optimal lengths, time limits, action limits and scoring rules are unchanged.

Each of the eight exams has four levels and its own time and action limits. The mean of their primary scores, multiplied by 100, gives the suite percentage. The success flag records completion of all four levels. The primary metric determines the score. Scores from the previous binary version are not directly comparable.

| Exam | Objective | Decisions | Seconds | Reference steps |
|---|---|---:|---:|---:|
| 1. primer | Match four single walls with short programs. | 40 | 180 | 11 |
| 2. stacks | Solve four one-wall puzzles using larger menus and deeper substitutions. | 56 | 110 | 17 |
| 3. paired | Find a shared program for both walls in each of four puzzles. | 64 | 74 | 20 |
| 4. partition | Apply one sequence to each pair of walls with six-step optimal programs. | 60 | 60 | 24 |
| 5. sprint | Solve four more pairs with a smaller margin for edits. | 50 | 52 | 24 |
| 6. triple | Choose from 14 transformations per level to match two pairs of walls, then two sets of three walls. | 46 | 46 | 26 |
| 7. precision | Compose a shared program for three walls per level using a menu of 16 transformations. | 38 | 40 | 28 |
| 8. minimal | Solve four triple-wall levels with only two spare actions. | 32 | 35 | 30 |

Run `bash game_first_exam/tests/benchmarks/cubecomposer/verify_harbor.command` with the project Harbor environment active and Docker running. It verifies all eight reference runs, a losing control and their recordings without a model call.
