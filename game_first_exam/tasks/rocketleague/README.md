# Rocket League 2D · Continuous match

[GameWorld-Games 25_rocket-league-2d](https://github.com/gameworld-project/GameWorld-Games/tree/e5ddb16df85b91a1d17bb0577621cc7c5e65d738/benchmark/25_rocket-league-2d) runs the local single-player page in Chromium. It supplies the opponent, physics, scoreboard, goal animations, restarts and RGB rendering. Each task uses one page at seed 42 from start to finish. The pinned game API has no terminal whistle. The public step budget ends the match with `step_limit`.

GameWorld seeds JavaScript randomness. The bundled GameMaker runtime also reads `new Date().getMilliseconds()` to initialize its own generator. The simulator aligns a blank document to a 16 ms frame boundary before loading the original HTML and resources. The first animation frame's millisecond field matches the seed. The simulator never writes to the car, ball or opponent.

| Task | Actions | Game time |
|---|---:|---:|
| [open](rocketleague-open-i01-standard/) | 192 | 30.72 s |
| [standard](rocketleague-standard-i01-standard/) | 156 | 24.96 s |
| [limited-boost](rocketleague-limited-boost-i01-standard/) | 132 | 21.12 s |
| [sprint](rocketleague-sprint-i01-standard/) | 114 | 18.24 s |

Each key combination lasts 160 ms with the clock paused between submissions. All boost commands send Space. The historical ID `limited-boost` denotes the 132-action match. The coding agent reads screenshots and the native scoreboard via GameClient. The direct vision agent selects one action from the same list based on the RGB frame and HUD.

The native API reports the player's goal count as its primary score. The benchmark scores completed matches by the player's share of both teams' goals. A 2–1 result earns 2/3. A scoreless match earns 0. Stopping early earns 0 to prevent a player from locking in a lead by quitting. The independent verifier checks each score change against the final scoreboard and accumulated goal difference. Binary success requires a completed win. The suite averages all four shares equally.

The independent-page comparison in `tests/benchmarks/rocketleague/compare_native.py` checks native state, score changes and terminal flags through 45 right actions and 21 consecutive boost actions.

[Native goal](../../../docs/demos/rocketleague/first-goal.mp4) · [Conceded goal](../../../docs/demos/rocketleague/conceded-goal.mp4)
