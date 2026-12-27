# Quantum Game with Photons · Fixed sockets verification

These 32 authored boards test optical routing with a known set of components. Only the listed sockets are editable. The free placement, inventory and drag controls of the original game are unavailable. This narrows the solution space. The symbolic grid exposes all socket positions. Original photon transport and detector checks decide each board, and the Exam counts completed boards. The offline comparison used upstream 531710c7b2eff76f61ea2afc036398abf4741b34. It checked 32 openings, 480 seeded configurations, 253 intermediate edits and 32 solutions. All 13,211 propagation states agreed on the same grids. This does not establish equivalence to the original editor.

## Entry points

| Observation | Action | Clock | Agent types | Tasks |
| --- | --- | --- | --- | ---: |
| native-state-v1 | enum | action-stepped | coding | 8 |

The coding entry runs a program against the public GameClient. The program reads the current observation, submits an action with the expected step and stops on done. The simulation advances on accepted actions. The session budget also covers planning, service startup and tool calls. Only the listed routes match the verified observation and action contracts. The viewer recording is not a live input device.

## Checks

- Merged upstream `a95d802ad086`. `python ci_checks/check-games.py` passed, including the frozen image, monitor, resource and verifier checks.
- Harbor 0.31.0 discovered all 8 tasks. The coding instruction preview selected `instruction.md`. Native regression tests passed.
- The Oracle used the same public interface as a coding controller. The agent could reach only the simulator. The independent verifier had no network. Runtime image IDs and Docker isolation records were checked. The monitor recorded the main container with no reported limit violation. Monitoring used the default report-only setting.
- Each result below matched the source task digest, terminal event, step count, reward sum and independent grade. Each recording contained the opening frame plus one frame per decision. No model was called.

| Oracle task | Seed | Steps | Frames | Ending | Metric | Score |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| quantum-primer-i01-standard | 42 | 19 | 20 | policy_stop | fraction_cleared | 1.0 |

Compare runs under matching conditions. Average valid repeats within each family and weight families equally. A complete result requires all planned trials. Keep incomplete runs out of the ranking. Equal scores share rank. The smoke sample above is not a suite score.

## Reproduction

Run from the repository root with the benchmark prerequisites installed.

```sh
python ci_checks/check-games.py
harbor run --game-suite quantum --standard --for-agent-type coding --list
harbor run --game-suite quantum --standard --family primer -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```
