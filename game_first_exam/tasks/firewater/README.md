# Fireboy and Watergirl in the Forest Temple

Each task runs one original GameWorld level. The agent sees RGB frames and submits paired moves through GameClient. Each level gives one point for a native clear. The benchmark score is 100 times the number of completed levels divided by the number of levels.

| Stage | Task | Native level | Objective | Solution |
|---:|---|---:|---|---|
| 1 | [mirror-descent](firewater-mirror-descent-i01-standard/) | 12 | Complete Forest Temple level 12 with both characters. | [Reference](firewater-mirror-descent-i01-standard/solution/) |
| 2 | [spring-crossing](firewater-spring-crossing-i01-standard/) | 3 | Complete Forest Temple level 3 with both characters. | [Reference](firewater-spring-crossing-i01-standard/solution/) |
| 3 | [wind-tunnels](firewater-wind-tunnels-i01-standard/) | 26 | Complete Forest Temple level 26 with both characters. | [Reference](firewater-wind-tunnels-i01-standard/solution/) |
| 4 | [balance-bridge](firewater-balance-bridge-i01-standard/) | 14 | Complete Forest Temple level 14 with both characters. | [Reference](firewater-balance-bridge-i01-standard/solution/) |
| 5 | [forest-exit](firewater-forest-exit-i01-standard/) | 1 | Complete Forest Temple level 1 with both characters. | [Reference](firewater-forest-exit-i01-standard/solution/) |

Each action advances six native game updates. The limit is 800 paired actions per level. Death ends that level. All levels are independent and equally weighted. The upstream game selects a fixed map by level and does not accept a seed. The task uses `seed = 0` as a placeholder. GameWorld always reports its default value of 42. See the capability flag and session default in [game_api.js](https://github.com/gameworld-project/GameWorld-Games/blob/e5ddb16df85b91a1d17bb0577621cc7c5e65d738/benchmark/12_fireboy-and-watergirl/game_api.js).

[Original level 1 clear](../../../docs/demos/firewater/level-1-clear.mp4) · [Missed jump](../../../docs/demos/firewater/level-1-missed-jump.mp4)

The build retrieves the pinned GameWorld game from its upstream repository. Oslo Albet retains the rights to the game. [Source and rights](https://github.com/gameworld-project/GameWorld-Games/blob/e5ddb16df85b91a1d17bb0577621cc7c5e65d738/benchmark/12_fireboy-and-watergirl/RIGHTS.md).

Run the reference and the negative control from the repository root.

```sh
harbor run --game-suite firewater --standard -a oracle
python game_first_exam/tests/benchmarks/firewater/missed_jump/run_harbor.py
```
