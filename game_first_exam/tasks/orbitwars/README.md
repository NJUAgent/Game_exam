# Orbit Wars

Finish first outright while meeting the objectives of each match or series.

| Exam | Seed | Decisions | Goal and Oracle replay |
|---|---:|---:|---|
| [duel](orbitwars-duel-i01-standard/) | 11 | 180 | [Win](../../../docs/demos/orbitwars/duel-win.mp4) |
| [arena](orbitwars-arena-i01-standard/) | 57 | 180 | [Win](../../../docs/demos/orbitwars/arena-win.mp4) |
| [rush](orbitwars-rush-i01-standard/) | 16 | 60 | Finish first outright against three native starter bots and own at least 15 non-comet planets at the end of this 60-turn match. [Win](../../../docs/demos/orbitwars/rush-win.mp4) |
| [orbit](orbitwars-orbit-i01-standard/) | 47 | 100 | Finish first outright against three native starter bots. At the end, your rotating planets must produce at least 40 ships per turn in total. Exclude comets. A planet rotates when its distance from (50,50) plus its radius is strictly below 50. [Win](../../../docs/demos/orbitwars/orbit-win.mp4) |
| [dominance](orbitwars-dominance-i01-standard/) | 21 | 150 | Finish first outright against three native starter bots. At match end own at least 34 non-comet planets and at least 5200 ships in total, counting all owned planet garrisons and fleets in flight. [Win](../../../docs/demos/orbitwars/dominance-win.mp4) |
| [relay](orbitwars-relay-i01-standard/) | 14 | 90 | Finish first and meet all 3 control windows during this 90-turn match. Hold a series of rotating planets and increase their combined production. [Win](../../../docs/demos/orbitwars/relay-win.mp4) |
| [sectors](orbitwars-sectors-i01-standard/) | 33 | 100 | Finish first and meet all 4 control windows during this 100-turn match. Expand into all four quadrants and maintain control as planets rotate. [Win](../../../docs/demos/orbitwars/sectors-win.mp4) |
| [supply](orbitwars-supply-i01-standard/) | 30 | 100 | Finish first and meet all 7 control windows during this 100-turn match. Build up garrisons on rotating planets while maintaining fleet strength and quadrant coverage. [Win](../../../docs/demos/orbitwars/supply-win.mp4) |
| [hegemony](orbitwars-hegemony-i01-standard/) | 24 | 100 | Finish first and meet all 7 control windows during this 100-turn match. Hold specified rotating planets, then coordinate production, reserves, expansion and four-quadrant control. [Win](../../../docs/demos/orbitwars/hegemony-win.mp4) |

## Fixed series

Report two separate family means. The orbitwars suite contains the nine single games with native openings. The orbitwars-series suite contains seven series with the same native starting rules. Do not pool those scores. Ties and unplayed matches earn zero. Each series receives one vote regardless of its match count.

| Exam | Seed | Decisions | Goal and Oracle replay |
|---|---:|---:|---|
| [frontier](orbitwars-frontier-i01-standard/) | 120, 121 | 150 | Win 2 matches of up to 75 turns each. Each seat starts with 10 ships. Your opponent is starter. [Reference](./orbitwars-frontier-i01-standard/solution/route.json) |
| [economy](orbitwars-economy-i01-standard/) | 810, 812, 813 | 255 | Win 3 matches of up to 85 turns each. Each seat starts with 10 ships. Your opponent is navigator. [Reference](./orbitwars-economy-i01-standard/solution/route.json) |
| [duress](orbitwars-duress-i01-standard/) | 867, 868, 891 | 261 | Win 3 matches of up to 87 turns each. Each seat starts with 10 ships. Your opponent is vanguard. [Reference](./orbitwars-duress-i01-standard/solution/route.json) |
| [scramble](orbitwars-scramble-i01-standard/) | 910, 918, 919 | 240 | Win 3 matches of up to 80 turns each. Each seat starts with 10 ships. Opponents in seat order are navigator, vanguard, starter. [Reference](./orbitwars-scramble-i01-standard/solution/route.json) |
| [encircled](orbitwars-encircled-i01-standard/) | 961, 964, 968 | 255 | Win 3 matches of up to 85 turns each. Each seat starts with 10 ships. Opponents in seat order are vanguard, navigator, sentinel. [Reference](./orbitwars-encircled-i01-standard/solution/route.json) |
| [outnumbered](orbitwars-outnumbered-i01-standard/) | 1013, 1014, 1015, 1021 | 360 | Win 4 matches of up to 90 turns each. Each seat starts with 10 ships. Opponents in seat order are navigator, vanguard, sentinel. [Reference](./orbitwars-outnumbered-i01-standard/solution/route.json) |
| [gauntlet](orbitwars-gauntlet-i01-standard/) | 1075, 1076, 1084, 1085 | 380 | Win 4 matches of up to 95 turns each. Each seat starts with 10 ships. Opponents in seat order are vanguard, navigator, navigator. [Reference](./orbitwars-gauntlet-i01-standard/solution/route.json) |

[Failure control](../../../docs/demos/orbitwars/duel-loss.mp4) · [Engine and evaluation](../../benchmarks/orbitwars/README.md)

Each family has one fixed instance. Each of the nine single matches earns 0 or 1. Each of the seven series earns the fraction of scheduled matches won. Report the mean of the nine single matches and the mean of the seven series separately. The clips are silent recordings from local reference runs. Short clips are slowed for review.
