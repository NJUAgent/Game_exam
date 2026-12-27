# Quantum Game with Photons verification

The 32 authored boards retain the upstream photon rules. Each has a finite stock and fixed optics. New stock starts at rotation zero. All empty cells accept placement. An edit can rotate, move or return an element. The reference checks used the original drag handler, stock, tiles, transport and detector logic from 531710c7b2eff76f61ea2afc036398abf4741b34. Across 32 openings, 480 sampled edits, 484 intermediate reference states and 32 solutions, the stock, locations, angles and 16,562 photon states agreed. A cleared board earns 0.25. All eight routes earned 1. The control and partial run earned 0 and 0.25. The last three budgets changed to 100, 105 and 132 to allow native placement and rotation as separate actions.

## Entry points

| Observation | Action | Clock | Agent types | Tasks |
| --- | --- | --- | --- | ---: |
| native-state-v1 | text | action-stepped | coding | 8 |

The coding entry runs a program against the public GameClient. The program reads the current observation, submits an action with the expected step and stops on done. The simulation advances on accepted actions. The session budget also covers planning, service startup and tool calls. Only the listed routes match the verified observation and action contracts. The viewer recording is not a live input device.

## Checks

- Merged upstream `a95d802ad086`. `python ci_checks/check-games.py` passed, including the frozen image, monitor, resource and verifier checks.
- Harbor 0.31.0 discovered all 8 tasks. The coding instruction preview selected `instruction.md`. Native regression tests passed.
- The Oracle used the same public interface as a coding controller. The agent could reach only the simulator. The independent verifier had no network. Runtime image IDs and Docker isolation records were checked. The monitor recorded the main container with no reported limit violation. Monitoring used the default report-only setting.
- Each result below matched the source task digest, terminal event, step count, reward sum and independent grade. Each recording contained the opening frame plus one frame per decision. No model was called.

| Oracle task | Seed | Steps | Frames | Ending | Metric | Score |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| quantum-primer-i01-standard | 42 | 31 | 32 | policy_stop | fraction_cleared | 1.0 |

Compare runs under matching conditions. Average valid repeats within each family and weight families equally. A complete result requires all planned trials. Keep incomplete runs out of the ranking. Equal scores share rank. The smoke sample above is not a suite score.

## Reproduction

Run from the repository root with the benchmark prerequisites installed.

```sh
python ci_checks/check-games.py
harbor run --game-suite quantum --standard --for-agent-type coding --list
harbor run --game-suite quantum --standard --family primer -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```
