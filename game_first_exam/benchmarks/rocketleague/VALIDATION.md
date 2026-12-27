# Rocket League 2D verification

A single game page stays open for the whole match. Goals use the native animation, restart and scoreboard. There is no boost quota. With seed 42 and right held for 45 decisions, the original and adapted pages agreed on state, score, reward and ending, including decision 44. A separate probe sent 21 consecutive boost presses. All reached the page. Each reference route won 1–0. A 192-step losing control finished 0–1. Native goals are reported separately. The grade is the fraction of all goals scored by the player after a complete match. Scoreless and incomplete matches earn zero.

## Entry points

| Observation | Action | Clock | Agent types | Tasks |
| --- | --- | --- | --- | ---: |
| native-rgb-v1 | enum | action-stepped | coding, direct_vlm | 4 |

The coding entry runs a program against the public GameClient. The program reads the current observation, submits an action with the expected step and stops on done. The simulation advances on accepted actions. The session budget also covers planning, service startup and tool calls. The direct vision controller consumes the PNG and returns one listed action per decision. The dedicated instructions were previewed without calling a model. Only the listed routes match the verified observation and action contracts. The viewer recording is not a live input device.

## Checks

- Merged upstream `a95d802ad086`. `python ci_checks/check-games.py` passed, including the frozen image, monitor, resource and verifier checks.
- Harbor 0.31.0 discovered all 4 tasks. The coding instruction preview selected `instruction.md`. Native regression tests passed.
- The Oracle used the same public interface as a coding controller. The agent could reach only the simulator. The independent verifier had no network. Runtime image IDs and Docker isolation records were checked. The monitor recorded the main container with no reported limit violation. Monitoring used the default report-only setting.
- Each result below matched the source task digest, terminal event, step count, reward sum and independent grade. Each recording contained the opening frame plus one frame per decision. No model was called.

| Oracle task | Seed | Steps | Frames | Ending | Metric | Score |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| rocketleague-open-i01-standard | 42 | 192 | 193 | step_limit | goal_share | 1.0 |

Compare runs under matching conditions. Average valid repeats within each family and weight families equally. A complete result requires all planned trials. Keep incomplete runs out of the ranking. Equal scores share rank. The smoke sample above is not a suite score.

## Reproduction

Run from the repository root with the benchmark prerequisites installed.

```sh
python ci_checks/check-games.py
harbor run --game-suite rocketleague --standard --for-agent-type coding --list
harbor run --game-suite rocketleague --standard --family open -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```
