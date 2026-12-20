# Connect Four · Five opponents

Each task contains three native PettingZoo games. The agent writes one controller for Red. After Red plays, Yellow opens in columns 3, 2 and 4 respectively across the games. Each completed win is worth a third, including when a later game ends in defeat. The verifier replays all moves and checks every reply. Multiply the mean of the five win rates by 100 for the suite score. For example, 9 wins in 15 games give 60 points.

| Series | Opponent after the opening |
|---|---|
| [fixed-opponent](connectfour-match-i01-standard/) | a player that takes immediate wins, blocks immediate threats and otherwise chooses a seeded legal column |
| [search-four](connectfour-search-four-i01-standard/) | a 4-ply center-weighted search opponent |
| [search-seven](connectfour-search-seven-i01-standard/) | a 7-ply opponent that forces immediate blocks and evaluates threats, forks and row parity |
| [search-nine](connectfour-search-nine-i01-standard/) | a 9-ply opponent that forces immediate blocks and evaluates threats, forks and row parity |
| [search-ten](connectfour-search-ten-i01-standard/) | a 10-ply opponent that forces immediate blocks and evaluates threats, forks and row parity |

The final three opponents search seven, nine and ten individual moves ahead. They take immediate wins, block forced replies and evaluate threats on odd and even rows. The same pinned policy is used for play and replay. Run `python game_first_exam/tests/benchmarks/connectfour/check_search.py` for their native win and loss controls.

[Native winning series](../../../docs/demos/connectfour/red-win.mp4) · [Losing control](../../../docs/demos/connectfour/red-loss.mp4)

The native renderer displays Yellow as dark gray. To regenerate the videos run `python game_first_exam/tests/benchmarks/connectfour/record_demos.py`. Run `bash game_first_exam/tests/benchmarks/connectfour/verify_harbor.command` for the introductory Harbor reference and control.
