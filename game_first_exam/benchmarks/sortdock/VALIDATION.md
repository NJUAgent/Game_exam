# Backorder Storehouse verification

The original HTML, A-Frame 0.9.2 and fonts are checked at build time. A player walks, turns, aims and clicks in an 800 × 500 RGB view. No rack IDs or hidden parcel list are given. The original first-in-first-out queue, 120-second game clock and score deductions apply. The outer agent budget is 600 seconds. All 12 seeded openings matched on two loads. All 12 routes reached the native goal. A four-item control with three wrong dispatches finished with 50 of 80 points and earned zero.

## Entry points

| Observation | Action | Clock | Agent types | Tasks |
| --- | --- | --- | --- | ---: |
| warehouse-rgb-v1 | text | action-stepped | coding | 12 |

The coding entry runs a program against the public GameClient. The program reads the current observation, submits an action with the expected step and stops on done. The simulation advances on accepted actions. The session budget also covers planning, service startup and tool calls. Only the listed routes match the verified observation and action contracts. The viewer recording is not a live input device.

## Checks

- Merged upstream `a95d802ad086`. `python ci_checks/check-games.py` passed, including the frozen image, monitor, resource and verifier checks.
- Harbor 0.31.0 discovered all 12 tasks. The coding instruction preview selected `instruction.md`. Native regression tests passed.
- The Oracle used the same public interface as a coding controller. The agent could reach only the simulator. The independent verifier had no network. Runtime image IDs and Docker isolation records were checked. The monitor recorded the main container with no reported limit violation. Monitoring used the default report-only setting.
- Each result below matched the source task digest, terminal event, step count, reward sum and independent grade. Each recording contained the opening frame plus one frame per decision. No model was called.

| Oracle task | Seed | Steps | Frames | Ending | Metric | Score |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| sortdock-inbound-i01-standard | 46 | 16 | 17 | native_terminated | win | 1 |

Compare runs under matching conditions. Average valid repeats within each family and weight families equally. A complete result requires all planned trials. Keep incomplete runs out of the ranking. Equal scores share rank. The smoke sample above is not a suite score.

## Reproduction

Run from the repository root with the benchmark prerequisites installed.

```sh
python ci_checks/check-games.py
harbor run --game-suite sortdock --standard --for-agent-type coding --list
harbor run --game-suite sortdock --standard --family inbound -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```
