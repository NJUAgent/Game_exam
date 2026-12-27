# Vex 3 verification

The browser waits for the original loader on a virtual frame boundary. No Phaser timing field is written. The reference and adapter pages at seed 42 both reached x = 361.85 on the third move with right held. Their traces matched through the first death. Inputs last up to 64 ms. A short tap advances 16 ms, which may finish before a physics step. All five milestone routes reached their goals.

## Entry points

| Observation | Action | Clock | Agent types | Tasks |
| --- | --- | --- | --- | ---: |
| native-rgb-v1 | enum | action-stepped | coding, direct_vlm | 5 |

The coding entry runs a program against the public GameClient. The program reads the current observation, submits an action with the expected step and stops on done. The simulation advances on accepted actions. The session budget also covers planning, service startup and tool calls. The direct vision controller consumes the PNG and returns one listed action per decision. The dedicated instructions were previewed without calling a model. Only the listed routes match the verified observation and action contracts. The viewer recording is not a live input device.

## Checks

- Merged upstream `a95d802ad086`. `python ci_checks/check-games.py` passed, including the frozen image, monitor, resource and verifier checks.
- Harbor 0.31.0 discovered all 5 tasks. The coding instruction preview selected `instruction.md`. Native regression tests passed.
- The Oracle used the same public interface as a coding controller. The agent could reach only the simulator. The independent verifier had no network. Runtime image IDs and Docker isolation records were checked. The monitor recorded the main container with no reported limit violation. Monitoring used the default report-only setting.
- Each result below matched the source task digest, terminal event, step count, reward sum and independent grade. Each recording contained the opening frame plus one frame per decision. No model was called.

| Oracle task | Seed | Steps | Frames | Ending | Metric | Score |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| vex3-conveyors-i01-standard | 42 | 59 | 60 | policy_stop | progress | 1.0 |

Compare runs under matching conditions. Average valid repeats within each family and weight families equally. A complete result requires all planned trials. Keep incomplete runs out of the ranking. Equal scores share rank. The smoke sample above is not a suite score.

## Reproduction

Run from the repository root with the benchmark prerequisites installed.

```sh
python ci_checks/check-games.py
harbor run --game-suite vex3 --standard --for-agent-type coding --list
harbor run --game-suite vex3 --standard --family conveyors -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```
