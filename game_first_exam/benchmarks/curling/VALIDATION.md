# Curling Simulator verification

The upstream input handler receives keyboard and mouse changes. Charge, release, sweeping and ice wear now run in the 120 Hz loop. Three sweep probes and all 20 challenge attempts were compared with single-frame stepping. The 51,017 frames agreed. Each drill keeps its medal thresholds and retry count. The decision cap allows 32 input batches per scheduled attempt. All ten reference pairs scored 1 and the losing control scored 0.

## Entry points

| Observation | Action | Clock | Agent types | Tasks |
| --- | --- | --- | --- | ---: |
| native-state-v1 | text | action-stepped | coding | 10 |

The coding entry runs a program against the public GameClient. The program reads the current observation, submits an action with the expected step and stops on done. The simulation advances on accepted actions. The session budget also covers planning, service startup and tool calls. Only the listed routes match the verified observation and action contracts. The viewer recording is not a live input device.

## Checks

- Merged upstream `a95d802ad086`. `python ci_checks/check-games.py` passed, including the frozen image, monitor, resource and verifier checks.
- Harbor 0.31.0 discovered all 10 tasks. The coding instruction preview selected `instruction.md`. Native regression tests passed.
- The Oracle used the same public interface as a coding controller. The agent could reach only the simulator. The independent verifier had no network. Runtime image IDs and Docker isolation records were checked. The monitor recorded the main container with no reported limit violation. Monitoring used the default report-only setting.
- Each result below matched the source task digest, terminal event, step count, reward sum and independent grade. Each recording contained the opening frame plus one frame per decision. No model was called.

| Oracle task | Seed | Steps | Frames | Ending | Metric | Score |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| curling-button-i01-standard | 0 | 14 | 15 | policy_stop | medal_score | 1.0 |

Compare runs under matching conditions. Average valid repeats within each family and weight families equally. A complete result requires all planned trials. Keep incomplete runs out of the ranking. Equal scores share rank. The smoke sample above is not a suite score.

## Reproduction

Run from the repository root with the benchmark prerequisites installed.

```sh
python ci_checks/check-games.py
python scripts/prepare_local_assets.py curling
harbor run --game-suite curling --standard --for-agent-type coding --list
harbor run --game-suite curling --standard --family button -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```
