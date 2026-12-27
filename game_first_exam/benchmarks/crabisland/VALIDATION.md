# Crab Island · Resource challenge verification

The native scene runs tile refresh, the plane, smoke and crab motion on the original random stream. Pure movement, diagonals, idle frames and simultaneous harvesting and building are available. Inputs can last 1–16 frames at 60 Hz. Short holds spend the same one decision as long ones. A one-frame press followed by 15 more produced the same game state as one continuous 16-frame press. The original page was compared at decision boundaries, including all nine winning routes, a losing route and mixed short inputs. The resource and health targets are additional Exam goals for an open-ended game. The observation uses numeric positions and nearby objects. Video is schematic.

## Entry points

| Observation | Action | Clock | Agent types | Tasks |
| --- | --- | --- | --- | ---: |
| native-state-v1 | enum | action-stepped | coding | 9 |

The coding entry runs a program against the public GameClient. The program reads the current observation, submits an action with the expected step and stops on done. The simulation advances on accepted actions. The session budget also covers planning, service startup and tool calls. Only the listed routes match the verified observation and action contracts. The viewer recording is not a live input device.

## Checks

- Merged upstream `a95d802ad086`. `python ci_checks/check-games.py` passed, including the frozen image, monitor, resource and verifier checks.
- Harbor 0.31.0 discovered all 9 tasks. The coding instruction preview selected `instruction.md`. Native regression tests passed.
- The Oracle used the same public interface as a coding controller. The agent could reach only the simulator. The independent verifier had no network. Runtime image IDs and Docker isolation records were checked. The monitor recorded the main container with no reported limit violation. Monitoring used the default report-only setting.
- Each result below matched the source task digest, terminal event, step count, reward sum and independent grade. Each recording contained the opening frame plus one frame per decision. No model was called.

| Oracle task | Seed | Steps | Frames | Ending | Metric | Score |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| crabisland-grove-i01-standard | 42 | 8 | 9 | policy_stop | win | 1 |

Compare runs under matching conditions. Average valid repeats within each family and weight families equally. A complete result requires all planned trials. Keep incomplete runs out of the ranking. Equal scores share rank. The smoke sample above is not a suite score.

## Reproduction

Run from the repository root with the benchmark prerequisites installed.

```sh
python ci_checks/check-games.py
harbor run --game-suite crabisland --standard --for-agent-type coding --list
harbor run --game-suite crabisland --standard --family grove -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```
