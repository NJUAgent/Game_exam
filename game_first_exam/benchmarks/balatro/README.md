# Balatro · eight antes

Use Balatro 1.0.1o-FULL with the pinned RealMyth21/balatro-bot engine. Set
`RCB_BALATRO_SRC` to a licensed local game directory containing `main.lua`. Only the
simulator mounts the game, read-only. No commercial game files are distributed.

## What the agent controls

Each task starts one continuous run at the first small blind. Write a program using
`GameClient`. The client exposes the current hand, visible card effects, blind
targets, cash, inventory, shop, packs and round resources. It hides face-down cards.
Use zero-based indices for hand and shop actions. Read the available verbs after
every move. The opening blind is selected automatically. Shopping and deck changes
persist across rounds. No skips or resets are available. The replay is for spectators.

## Scoring

Each ante has a small blind, a big blind and a boss. After clearing `n` blinds,
the run scores `S(n) = (2 ** (n / 6) - 1) / 15`. Each clear pays exactly
`S(n) - S(n - 1)` once at round evaluation. This makes the corresponding blind
two antes later worth twice as much. Half the run earns 20%,
and the final boss adds about 11.64 percentage points. Keep the unrounded score
for grading.

| Blinds cleared | 0 | 6 | 12 | 18 | 21 | 22 | 23 | 24 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Points out of 100 | 0 | 6.67 | 20.00 | 46.67 | 68.76 | 77.99 | 88.36 | 100 |

A failed blind, a timeout or an early stop preserves all previous credit.
Shopping and retaining money add no points. Full credit requires clearing
the final boss at round evaluation with the native win flag. The engine can
set that flag on a final boss loss, which earns credit for 23 clears.

## Deck and stake matrix

The [nine tasks](../../tasks/balatro/README.md) cover each combination once.
Red Deck adds a discard per round. Checkered starts with hearts and spades only.
Plasma balances chips and multiplier and doubles base blind targets.
White Stake is the baseline. Red Stake removes the small blind payout.
Black Stake also increases target scaling and can introduce Eternal Jokers.

Each cell is a separate family with one run. The family macro mean gives every
cell weight 1/9. Score each run before averaging. Report the full clear rate
separately. Missing cells leave the matrix incomplete. Seeds are fixed for
reproducibility and can differ between cells, so comparisons also reflect
opening variation.

## Validation

List with `harbor run --game-suite balatro --standard --list`. Run
`bash game_first_exam/tests/benchmarks/balatro/verify_harbor.command` for full
oracles and the loss control. Some native builds draw different cards mid-run.
Reference programs choose continuations using the public observation.
