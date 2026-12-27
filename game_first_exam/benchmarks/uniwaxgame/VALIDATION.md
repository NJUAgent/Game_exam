# Uniwax verification

All eight islands use their original starters. Each independent Exam opens at the preceding native card choice with no previous purchases or hearts. The card handler charges one heart when available. The selected item is carried into the island. No inventory is forced. The B key undoes the last turn. Fog and hidden Shadow positions are filtered in public views. The tests compare each of the three offers per island, eight winning routes and a loss with the page. A choice costs one action. Budgets were raised only where the longer native route needed room for the selection and corrections. Seed 42 and the island objectives are unchanged.

## Entry points

| Observation | Action | Clock | Agent types | Tasks |
| --- | --- | --- | --- | ---: |
| native-card-choice-v1 | enum | action-stepped | coding | 8 |

The coding entry runs a program against the public GameClient. The program reads the current observation, submits an action with the expected step and stops on done. The simulation advances on accepted actions. The session budget also covers planning, service startup and tool calls. Only the listed routes match the verified observation and action contracts. The viewer recording is not a live input device.

## Checks

- Merged upstream `a95d802ad086`. `python ci_checks/check-games.py` passed, including the frozen image, monitor, resource and verifier checks.
- Harbor 0.31.0 discovered all 8 tasks. The coding instruction preview selected `instruction.md`. Native regression tests passed.
- The Oracle used the same public interface as a coding controller. The agent could reach only the simulator. The independent verifier had no network. Runtime image IDs and Docker isolation records were checked. The monitor recorded the main container with no reported limit violation. Monitoring used the default report-only setting.
- Each result below matched the source task digest, terminal event, step count, reward sum and independent grade. Each recording contained the opening frame plus one frame per decision. No model was called.

| Oracle task | Seed | Steps | Frames | Ending | Metric | Score |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| uniwaxgame-islet-i01-standard | 42 | 19 | 20 | native_terminated | win | 1 |

Compare runs under matching conditions. Average valid repeats within each family and weight families equally. A complete result requires all planned trials. Keep incomplete runs out of the ranking. Equal scores share rank. The smoke sample above is not a suite score.

## Reproduction

Run from the repository root with the benchmark prerequisites installed.

```sh
python ci_checks/check-games.py
harbor run --game-suite uniwaxgame --standard --for-agent-type coding --list
harbor run --game-suite uniwaxgame --standard --family islet -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```
