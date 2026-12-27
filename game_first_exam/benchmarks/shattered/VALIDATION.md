# Shattered Pixel Dungeon · Single-floor expeditions verification

The original 3.2.3 scheduler handles movement, attacks, enemy turns, hunger, traps and damage. A fresh Warrior starts on the selected floor. The Exam ends at death, the specified stair objective or the budget. This single-floor task excludes campaign progression, equipment changes, consumables and chest interactions. The headless hooks and random stream are documented in the benchmark README.

The level, collection quota and decision budget are unchanged. New native seeds for reservoir, ruins and caverns are 11, 84 and 173. The other seeds stay at 42. Two repetitions of each of six successful routes matched every state fingerprint. End health ranged from 9 to 20. A losing control earned zero. In 18 additional runs, engaging enemies caused four deaths in six attempts. The wait and exploration traces accumulated hunger.

## Entry points

| Observation | Action | Clock | Agent types | Tasks |
| --- | --- | --- | --- | ---: |
| native-state-v1 | enum | action-stepped | coding | 6 |

The coding entry runs a program against the public GameClient. The program reads the current observation, submits an action with the expected step and stops on done. The simulation advances on accepted actions. The session budget also covers planning, service startup and tool calls. Only the listed routes match the verified observation and action contracts. The viewer recording is not a live input device.

## Checks

- Merged upstream `a95d802ad086`. `python ci_checks/check-games.py` passed, including the frozen image, monitor, resource and verifier checks.
- Harbor 0.31.0 discovered all 6 tasks. The coding instruction preview selected `instruction.md`. Native regression tests passed.
- The Oracle used the same public interface as a coding controller. The agent could reach only the simulator. The independent verifier had no network. Runtime image IDs and Docker isolation records were checked. The monitor recorded the main container with no reported limit violation. Monitoring used the default report-only setting.
- Each result below matched the source task digest, terminal event, step count, reward sum and independent grade. Each recording contained the opening frame plus one frame per decision. No model was called.

| Oracle task | Seed | Steps | Frames | Ending | Metric | Score |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| shattered-drain-i01-standard | 42 | 13 | 14 | policy_stop | expedition_score | 1.0 |

Compare runs under matching conditions. Average valid repeats within each family and weight families equally. A complete result requires all planned trials. Keep incomplete runs out of the ranking. Equal scores share rank. The smoke sample above is not a suite score.

## Reproduction

Run from the repository root with the benchmark prerequisites installed.

```sh
python ci_checks/check-games.py
harbor run --game-suite shattered --standard --for-agent-type coding --list
harbor run --game-suite shattered --standard --family drain -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```
