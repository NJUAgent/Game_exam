# CodinGame · Minesweeper

**Task.** Clear a 30 by 16 board with 99 hidden mines by revealing safe cells.

## Rules

- The first reveal opens a safe region. A revealed number gives the count of mines in the eight neighboring cells. Revealing a mine loses immediately. The native board has a 600-turn limit.
{{condition}}

## Scoring

A native win earns 1 and a failure earns 0. The exam averages results over the scheduled hidden boards.

{{client}}

### Observations

Read 16 lines on each turn, each with 30 space-separated cells. A `?` is hidden, a `.` is revealed with no neighboring mines, and `1` through `8` are the neighboring mine counts. Coordinates start at zero, with x increasing to the right and y downwards.

### Actions and feedback

Print `x y` to reveal one cell. Extra `x y` pairs place visual flags only. They do not open cells or count toward winning. Read the next board to see all cells exposed by the reveal. The game ends once every safe cell has been revealed or the referee reports failure. The first reply has 1,000 ms and subsequent replies have 50 ms.
