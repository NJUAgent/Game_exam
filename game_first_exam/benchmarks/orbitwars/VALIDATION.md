# Orbit Wars verification

The orbitwars suite covers nine native openings. Score the seven adjusted openings separately with orbitwars-handicap. The duress series sets the player's opening garrison to 6 and the opponent's to 22 instead of 10 each. Standings use outright match wins. Ties and unplayed rounds earn zero. Each series counts once, independently of its number of games.

## Entry points

| Observation | Action | Clock | Agent types | Tasks |
| --- | --- | --- | --- | ---: |
| native-state-v1 | text | action-stepped | coding | 16 |

The coding entry runs a program against the public GameClient. The program reads the current observation, submits an action with the expected step and stops on done. The simulation advances on accepted actions. The session budget also covers planning, service startup and tool calls. Only the listed routes match the verified observation and action contracts. The viewer recording is not a live input device.

## Checks

- Merged upstream `a95d802ad086`. `python ci_checks/check-games.py` passed, including the frozen image, monitor, resource and verifier checks.
- Harbor 0.31.0 discovered all 16 tasks. The coding instruction preview selected `instruction.md`. Native regression tests passed.
- The Oracle used the same public interface as a coding controller. The agent could reach only the simulator. The independent verifier had no network. Runtime image IDs and Docker isolation records were checked. The monitor recorded the main container with no reported limit violation. Monitoring used the default report-only setting.
- Each result below matched the source task digest, terminal event, step count, reward sum and independent grade. Each recording contained the opening frame plus one frame per decision. No model was called.

| Oracle task | Seed | Steps | Frames | Ending | Metric | Score |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| orbitwars-duress-i01-standard | 867 | 261 | 262 | native_terminated | win | 1.0 |
| orbitwars-duel-i01-standard | 11 | 180 | 181 | native_terminated | win | 1 |

## Reproduction

Run from the repository root with the benchmark prerequisites installed.

```sh
python ci_checks/check-games.py
harbor run --game-suite orbitwars --standard --for-agent-type coding --list
harbor run --game-suite orbitwars --standard --family duel -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
harbor run --game-suite orbitwars-handicap --standard --for-agent-type coding --list
harbor run --game-suite orbitwars-handicap --standard --family duress -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```
