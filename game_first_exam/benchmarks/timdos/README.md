# The Incredible Machine

This independent MS-DOS benchmark uses js-dos and the original game via the [VideoGameBench](https://github.com/alexzhang13/videogamebench) interface. The game archive stays external and is verified against its SHA-256 during the simulator build. The coding agent reads RGB frames and sends controls through GameClient.

Each task earns the fraction of ordered milestones reached on native frames. The final score is 100 times the mean of these 3 task scores. Only full completion sets the binary success flag. Results from other games are excluded.

| Task | Goal | Milestones | Reference actions |
|---|---|---:|---:|
| [1](../../tasks/timdos/timdos-incredible-machine-i01-standard/) | Power the lower conveyor | 1 | 17 |
| [2](../../tasks/timdos/timdos-incredible-machine-i02-standard/) | Finish the first puzzle | 2 | 37 |
| [3](../../tasks/timdos/timdos-incredible-machine-i03-standard/) | Solve both puzzles in order | 4 | 68 |

Run `harbor run --game-suite timdos --standard --list` to enumerate the frozen tasks. Run `harbor run --game-suite timdos --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y` to replay the references.
