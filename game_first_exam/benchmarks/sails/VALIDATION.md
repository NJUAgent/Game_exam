# Sails verification

All 12 voyages use the original Worker and Canvas with unfiltered ports and commodities. Keyboard holds drive steering, anchoring and order entry. Direct travel and batch orders are gone. The final voyage reaches the first debt collection in 634 actions and 55,229 frames. The terminal comparison at seed 53 matched all 635 sampled images on the original Worker. The route visited 16 islands and made 22 trades, with 17,959 cash at collection. The original page displayed the positive verdict after dismissing the dialog. A separate comparison replayed identical keys at all 12 seeds against an untouched Worker. Its 263 sampled images matched across 10,612 animation frames. The ship clock advances with the controls. Planning still counts against the session budget.

## Entry points

| Observation | Action | Clock | Agent types | Tasks |
| --- | --- | --- | --- | ---: |
| native-state-v1 | text | action-stepped | coding | 12 |

The coding entry runs a program against the public GameClient. The program reads the current observation, submits an action with the expected step and stops on done. The simulation advances on accepted actions. The session budget also covers planning, service startup and tool calls. Only the listed routes match the verified observation and action contracts. The viewer recording is not a live input device.

## Checks

- Merged upstream `a95d802ad086`. `python ci_checks/check-games.py` passed, including the frozen image, monitor, resource and verifier checks.
- Harbor 0.31.0 discovered all 12 tasks. The coding instruction preview selected `instruction.md`. Native regression tests passed.
- The Oracle used the same public interface as a coding controller. The agent could reach only the simulator. The independent verifier had no network. Runtime image IDs and Docker isolation records were checked. The monitor recorded the main container with no reported limit violation. Monitoring used the default report-only setting.
- Each result below matched the source task digest, terminal event, step count, reward sum and independent grade. Each recording contained the opening frame plus one frame per decision. No model was called.

| Oracle task | Seed | Steps | Frames | Ending | Metric | Score |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| sails-dock-i01-standard | 42 | 17 | 18 | policy_stop | win | 1 |

Compare runs under matching conditions. Average valid repeats within each family and weight families equally. A complete result requires all planned trials. Keep incomplete runs out of the ranking. Equal scores share rank. The smoke sample above is not a suite score.

## Reproduction

Run from the repository root with the benchmark prerequisites installed.

```sh
python ci_checks/check-games.py
harbor run --game-suite sails --standard --for-agent-type coding --list
harbor run --game-suite sails --standard --family dock -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```
