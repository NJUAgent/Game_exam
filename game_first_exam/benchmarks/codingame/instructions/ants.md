# CodinGame · Ants

You control a colony on a graph of hexagonal cells. Crystals score points. Eggs grow your colony.

**Task.** Direct your ants to harvest crystals and beat your opponent.

## Rules

- **League 3.** {{schedule}} The match stops when crystals run out, when the remaining crystals cannot change the lead, or when the referee reaches its turn limit of 100.
- Beacons last one turn. Relative strength allocates ants among targets. Ants move at most one edge, then harvest eggs before crystals. A resource needs a continuous chain of your ants to a base. The strongest chain carries up to its smallest ant count, limited by remaining resources. At a contested cell, the weaker connection to base cannot carry through it. Eggs add ants at your bases.
{{condition}}

## Scoring

Harvested crystals give one point each. If crystal scores tie between active players, the referee compares their remaining ant counts. {{scoring}} The referee assigns -1 to a disqualified bot.

{{client}}

### Observations

Read the following initial lines once, before the first round.

| Line | Fields |
|---|---|
| 1 | Number of cells |
| For each cell, in ID order | Resource type, initial amount, six neighbour IDs |
| After the cells | Number of bases per side |
| Next two lines | Your base IDs, then the opponent's base IDs |

Cell IDs start at zero. A neighbour ID of -1 means that direction is missing. Resource types are 0 for empty, 1 for eggs, and 2 for crystals. Each round, for every cell in the same order, read `remaining_resources my_ants opponent_ants`. League 3 has no separate score lines.

### Actions and feedback

- `BEACON cell strength` sets a beacon on one cell. Ants take shortest paths to assigned beacons.
- `LINE start end strength` places beacons on the referee's shortest path between those cells.
- `WAIT` issues no commands.

Put multiple commands on the same line, separated by semicolons. Use valid cell IDs and positive integers for active beacon strengths. `print("WAIT", flush=True)` illustrates the output syntax. The first response has 1,000 ms and each subsequent response has 100 ms.
