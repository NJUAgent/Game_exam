# Orbit Wars verification

The Kaggle interpreter creates all 31 openings. No post-reset ship edits are applied. In duress both home planets start with 10 ships. The reference controller won its opening match 535 to 525. The same public observations drive the opponents and controller. The nine individual games use the native Starter. The seven series introduce stronger policies with the same actions and resources. The upstream comparison covered all 16 exams and 31 matches.

A separate strength check rotated seats. The nine duel maps used every ordered pair of distinct policies, 108 games. Navigator won 40, Vanguard 39, Sentinel 21, Starter 0 and eight were tied. Across 22 four-player maps with eight seat orders each, Vanguard won 82, Navigator 55, Starter 20 and Sentinel 19. These are match counts from a fixed schedule. The results support using Navigator and Vanguard for hard matches. They are separate from controller grades.

Report the single-match and series family means separately. A series earns its outright wins divided by scheduled matches. Ties and unplayed matches earn zero. Each series carries one vote regardless of length.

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
harbor run --game-suite orbitwars-series --standard --for-agent-type coding --list
harbor run --game-suite orbitwars-series --standard --family duress -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```
