# Native Procgen integration

These tasks run Procgen 0.10.7 through the native Gym3 interface. Each accepted public action maps to one native action index. Observations contain a single 64×64 RGB frame. The native episode boundary keeps the last frame of the evaluated episode and records the native completion flag. Step and wall-clock exhaustion use the shared Game Exam runtime.

The trusted task copies the adapter and schema into the simulator and the metric rules and schema into the isolated verifier. Only a public client is copied into the agent environment. Existing pinned CoinRun dependencies are reused. The released game code, levels and asset generation are provided by the upstream engine.

## Run with Harbor

`harbor run --game-suite procgen-exam --standard --list` lists the main suite. The remaining tasks are in `coinrun`, `procgen-mechanisms` and `procgen-variants`. All four suites use Harbor's standard agent allowlist and independent verifier.

The coding entry uses GameClient and returns native RGB frames. The current direct image agent does not accept the frozen native-rgb-64-v1 profile, so it is not declared. There is no browser or live GUI entry. There are 36 frozen tasks across these suites. Thirty belong to the Procgen benchmark; six CoinRun tasks are split between coinrun (three) and procgen-exam (three). Twenty-five tasks provide revalidated reference solutions with oracle=full, comprising all six CoinRun tasks and 19 other Procgen tasks. The remaining 11 Procgen tasks retain oracle=none because their available replay strategies did not succeed. This does not prove those tasks unsolvable.
