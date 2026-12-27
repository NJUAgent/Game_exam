# Hill Climb Racing Env verification

Both original failures reproduced on linux/amd64. The old endurance controller crashed at 468 m and earned 0.8. The saddle terrain at x = 23 m differed by one float32 unit between architectures. The test image now installs gcc and libc6-dev and builds noise 1.2.2 with floating-point contraction off. The terrain, five checkpoints and budgets are unchanged. The endurance controller changes its pitch threshold from 0.48 to 0.52. Reaching a course target is a policy stop. The native engine still decides crashes and stuck timeouts.

The pinned upstream archive is a696c230e6cc68c34803768b10c18e78ccbdb66a. The source and asset comparison covered 24 files including 13 sprites. Fresh linux/amd64 and linux/arm64 test builds each passed nine reference drives with score 1 and one coasting control with score 0. The HTTP tests replayed the same controls in a separate native environment and checked observations, rewards and endings at each decision. The two platforms matched at reset. Box2D accumulated different trajectories later. On amd64 the saddle and endurance controllers needed 63 and 315 decisions. On arm64 they needed 60 and 324. Use a single architecture for comparisons.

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
| hillclimb-endurance-i01-standard | 21 | 324 | 325 | policy_stop | checkpoints | 1.0 |
| hillclimb-saddle-i01-standard | 3 | 60 | 61 | policy_stop | checkpoints | 1.0 |

Compare runs under matching conditions. Average valid repeats within each family and weight families equally. A complete result requires all planned trials. Keep incomplete runs out of the ranking. Equal scores share rank. The smoke sample above is not a suite score.

## Reproduction

Run from the repository root with the benchmark prerequisites installed.

```sh
python ci_checks/check-games.py
harbor run --game-suite hillclimb --standard --for-agent-type coding --list
harbor run --game-suite hillclimb --standard --family endurance --family saddle -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```
