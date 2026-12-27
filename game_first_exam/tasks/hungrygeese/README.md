# Hungry Geese · win rate

One [coding task](hungrygeese-league-i01-standard/) plays all 20 matches in order
with a shared time budget. Each outright first place earns five points.
[Opponent testing and scoring](../../benchmarks/hungrygeese/README.md) cover
the four fixed lineups and the native survival and length ranking.

The reference controller searches for accessible food and penalizes unsafe
moves. On each frozen map we tried local policy profiles starting at 0 and
kept the first outright win. Each profile seeds the policy's risk, space
and tie-breaking parameters. All 20 consecutive openings were retained.
The reference run is an attainability check on known openings.

| Match | Seed | Block | Profile | Reference turns | Native scores by seat |
|---:|---:|---|---:|---:|---|
| 1 | 201 | basic | 0 | 176 | 17729, 9714, 17615, 3105 |
| 2 | 202 | basic | 1 | 161 | 16228, 3608, 9109, 16115 |
| 3 | 203 | basic | 8 | 96 | 9714, 8113, 9618, 2604 |
| 4 | 204 | basic | 2 | 135 | 13621, 5809, 2804, 13525 |
| 5 | 205 | basic | 0 | 139 | 14019, 13919, 10212, 6909 |
| 6 | 206 | greedy | 18 | 176 | 17719, 10413, 6709, 17627 |
| 7 | 207 | greedy | 0 | 118 | 11923, 3306, 6709, 11820 |
| 8 | 208 | greedy | 9 | 128 | 12915, 7914, 10415, 12822 |
| 9 | 209 | greedy | 5 | 173 | 17427, 17322, 3103, 5312 |
| 10 | 210 | greedy | 9 | 117 | 11824, 11715, 5810, 4005 |
| 11 | 211 | space | 1 | 175 | 17616, 17526, 4508, 11922 |
| 12 | 212 | space | 1 | 124 | 12520, 8612, 8109, 12420 |
| 13 | 213 | space | 2 | 134 | 13516, 13425, 7808, 5806 |
| 14 | 214 | space | 22 | 123 | 12422, 10312, 12315, 9314 |
| 15 | 215 | space | 1 | 152 | 15320, 3706, 15223, 11418 |
| 16 | 216 | search | 18 | 111 | 11221, 11118, 8014, 6514 |
| 17 | 217 | search | 3 | 80 | 8110, 8015, 6509, 8012 |
| 18 | 218 | search | 1 | 126 | 12719, 3808, 12612, 12616 |
| 19 | 219 | search | 6 | 181 | 18222, 18120, 7115, 12321 |
| 20 | 220 | search | 17 | 142 | 14317, 10316, 14219, 5810 |
