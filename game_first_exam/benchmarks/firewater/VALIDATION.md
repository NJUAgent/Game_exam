# Fireboy and Watergirl verification

## Level 3 wind regression

The level uses two updrafts. The native wind strength depends on the Phaser clock, so the same starting coordinates can lead to different jumps. On Linux amd64 the original inputs missed the high platform, leaving both characters outside their exits at action 265. Another 25 idle actions did not finish the level.

The reference now stays against the outside walls during the ascent and turns inward near the top. The opening fingerprint, native wind, six physics updates per input, 800-action budget and exit check are unchanged. The [regression test](../../tests/benchmarks/firewater/check_updraft.py) varies only the pre-input wait. Both test starts (6000 and 6496 ms) reached `level_completed` on action 236. The same inputs also cleared the unmodified Linux amd64 simulator at an opening clock of 7760 ms and both Linux arm64 Harbor replays on action 236. The late jump on level 1 failed at action 38 and scored zero.

## Entry points

| Observation | Action | Clock | Agent types | Tasks |
| --- | --- | --- | --- | ---: |
| native-rgb-v1 | enum | action-stepped | coding, direct_vlm | 5 |

The coding entry runs a program against the public GameClient. The program reads the current observation, submits an action with the expected step and stops on done. The simulation advances on accepted actions. The session budget also covers planning, service startup and tool calls. The direct vision controller consumes the PNG and returns one listed action per decision. The dedicated instructions were previewed without calling a model. Only the listed routes match the verified observation and action contracts. The viewer recording is not a live input device.

## Checks

- Merged upstream `a95d802ad086`. `python ci_checks/check-games.py` passed, including the frozen image, monitor, resource and verifier checks.
- Harbor 0.31.0 discovered all 5 tasks. The coding instruction preview selected `instruction.md`. Harbor integration tests passed.
- The Oracle used the same public interface as a coding controller. The agent could reach only the simulator. The independent verifier had no network. Runtime image IDs and Docker isolation records were checked. The monitor recorded the main container with no reported limit violation. Monitoring used the default report-only setting.
- Each result below matched the source task digest, terminal event, step count, reward sum and independent grade. Each recording contained the opening frame plus one frame per decision. No model was called.

| Oracle task | Seed | Steps | Frames | Ending | Metric | Score |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| firewater-mirror-descent-i01-standard | 0 | 149 | 150 | native_terminated | success | 1 |
| firewater-spring-crossing-i01-standard | 0 | 236 | 237 | native_terminated | success | 1 |
| firewater-wind-tunnels-i01-standard | 0 | 339 | 340 | native_terminated | success | 1 |
| firewater-balance-bridge-i01-standard | 0 | 365 | 366 | native_terminated | success | 1 |
| firewater-forest-exit-i01-standard | 0 | 474 | 475 | native_terminated | success | 1 |

Compare runs under matching conditions. Average valid repeats within each family and weight families equally. A complete result requires all planned trials. Keep incomplete runs out of the ranking. Equal scores share rank.

## Reproduction

Run from the repository root with the benchmark prerequisites installed.

```sh
python ci_checks/check-games.py
harbor run --game-suite firewater --standard --for-agent-type coding --list
harbor run --game-suite firewater --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```

To reproduce the wind regression with the simulator dependencies installed, point `ASSETS` to the pinned Forest Temple directory containing `game/index.html`.

```sh
python game_first_exam/tests/benchmarks/firewater/check_updraft.py "$ASSETS"
```
