# CodinGame · Olymbits

Three players compete in hurdles, archery, speed skating and diving. The same direction controls all four events.

**Task.** Win medals across the four events to finish above both opponents.

## Rules

- **Three seats.** Your bot plays all six seat assignments against the same two opponents on each scheduled seed. A match runs for at most 100 rounds and can end early if fewer than two players remain active.
{{condition}}

## Scoring

An event contributes three points per gold medal and one per silver medal. Multiply the four event scores to get the native total. Each match gives win credit against each opponent separately. A win is 1, a tie is 0.5, and a loss is 0. Average the two opponent comparisons, then over six seat orders per seed and across seeds. Tied players receive the same best medal for their place. The referee assigns -1 to a disqualified bot.

{{client}}

### Observations

First read your player ID (0, 1 or 2) and the number of events on separate lines. Each round starts with three scoreboard rows in player ID order. A row has the total score and then four triples of gold, silver and bronze medal counts, in event order. Read four event lines after this. Each line has a state string followed by seven integers, numbered 0 to 6 here.

| Event | State string | Registers |
|---|---|---|
| Hurdles | Track, with `#` for hurdles | 0–2 positions, 3–5 stun timers |
| Archery | Remaining wind strengths in order | 0–5 cursor positions as three `(x,y)` pairs |
| Speed skating | The current ordering of the letters U, D, L and R | 0–2 positions, 3–5 risk or negative stun counters, 6 turns remaining |
| Diving | Remaining sequence of U, D, L and R to match | 0–2 points, 3–5 current combo lengths |

Unused registers are padding. `GAME_OVER` marks an event that is between heats. The four input lines remain in the listed order.

### Actions and feedback

Send exactly one of `UP`, `DOWN`, `LEFT` or `RIGHT`. In hurdles, LEFT, DOWN and RIGHT move up to one, two and three cells respectively. UP moves up to two cells and jumps only over the first cell. Hitting a hurdle stops movement and stuns for three turns. The first finisher ends the heat. Rank by distance advanced.

- **Archery.** Move by the first wind digit in the chosen direction, clamping each axis to −20…20. Up decreases y. Closest to the origin wins when wind runs out.
- **Skating.** Direction indices 0–3 advance 1, 2, 2, 3 spaces and change risk by −1, 0, +1, +2 respectively. Sharing a space on the ten-space loop adds 2 risk. At 5 or more, risk resets and you miss two turns. Greatest total progress wins.
- **Diving.** Match the first letter to increase your combo by one and add the new combo to your points. A miss resets the combo. Highest points win.

`print("UP", flush=True)` illustrates the output syntax. The first response has 1,000 ms and subsequent responses have 50 ms.
