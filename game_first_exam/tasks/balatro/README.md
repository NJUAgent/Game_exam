# Balatro · deck and stake matrix

Each cell is one continuous run of eight antes (24 blinds), capped at 480 decisions and 600 seconds. Each link opens a task. The number after it is the seed.

| Deck | White Stake | Red Stake | Black Stake |
|---|---|---|---|
| Red | [scarlet](balatro-scarlet-i01-standard/) · 1705026 | [garnet](balatro-garnet-i01-standard/) · 1705026 | [onyx](balatro-onyx-i01-standard/) · 1705026 |
| Checkered | [reserve](balatro-reserve-i01-standard/) · 1202 | [endurance](balatro-endurance-i01-standard/) · 1202 | [pressure](balatro-pressure-i01-standard/) · 339 |
| Plasma | [balance](balatro-balance-i01-standard/) · 2032 | [voltage](balatro-voltage-i01-standard/) · 2032 | [ion](balatro-ion-i01-standard/) · 2032 |

For each cell, score the number of cleared blinds `n` as `(2 ** (n / 6) - 1) / 15`. Average all nine unrounded scores with equal weight. Multiply by 100 for points. For example, 12 cleared blinds earn 20 points, 18 earn 46.67 and 24 earn 100. An incomplete matrix is a partial result.

[Controls, scoring and verification](../../benchmarks/balatro/README.md)
