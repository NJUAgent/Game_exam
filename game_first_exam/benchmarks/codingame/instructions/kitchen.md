# CodinGame · Code a la Mode

**Task.** Cook and deliver orders in a shared kitchen. Three chefs enter the match and every pair cooks one round together. Your score is the sum from the two rounds you play.

## Rules

- Work with the partner currently in the kitchen. Take a dish, assemble ingredients, and deliver a matching order through the window. Both chefs share each round's points. Ingredient crates, the chopping board and the oven serve both chefs. The window consumes even an unmatched dish. Check the current orders first. See the kitchen reference for recipes, transfers and oven timers.
{{condition}}

## Scoring

The referee sums your two shared kitchen scores for the native ranking. A disqualified chef is ranked by the native result. Compare your native score separately against each other chef, earning 1 for a win, 0.5 for a tie and 0 for a loss. Average over both comparisons and all six seat orders per seed, then over the scheduled seeds.

{{client}}

### Observations

Once at the start of the match, read the number of possible orders, their item strings and awards, then the seven rows of the 11-column kitchen. The map uses `.` for walkable cells, `#` for ordinary tables, and `0` and `1` for chef spawn cells. Special stations are `D` dishes, `W` window, `B` blueberries, `I` ice cream, `S` strawberries, `C` chopping board, `H` dough and `O` oven.

For each action, read the current round’s turns remaining, your `x y item`, your partner's `x y item`, the number of occupied tables and their `x y item` rows, the oven contents and timer, then the number of orders waiting and their `item award` rows. Coordinates are zero-based. A held-item field of `NONE` means empty hands. The turn counter starts again when the referee pairs you with another chef. Keep reading the same per-action format after a counter reaches zero or increases. The referee sends the list of possible orders and the map once per match.

### Actions and feedback

Print `MOVE x y`, `USE x y`, or `WAIT`. `USE` interacts with a table or station one square away, including diagonally. From farther away it only moves you closer. Check your next hand and table state. Only the active chef receives input on a given turn. The first reply has 1,000 ms and subsequent replies have 50 ms.
