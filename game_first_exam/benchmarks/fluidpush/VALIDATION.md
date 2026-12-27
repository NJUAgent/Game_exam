# Push Back verification

The default x86 renderer differed on eight boards. The pinned Mesa and LLVM build now uses a single llvmpipe worker, 128-bit vectors and an SSE2 ceiling on x86. Two initializations for each of 12 boards on each of amd64 and arm64 matched the original fingerprints, 48 checks in total. Later trajectories may diverge across architectures. Compare results on the same platform. The delta reference uses observed particles to correct its route and won after 87 decisions on arm64 and 95 on amd64. Both traces matched the page on the same platform.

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
| fluidpush-delta-i01-standard | 42 | 87 | 88 | native_terminated | win | 1 |
| fluidpush-arc-i01-standard | 42 | 167 | 168 | native_terminated | win | 1 |
| fluidpush-bay-i01-standard | 42 | 97 | 98 | native_terminated | win | 1 |
| fluidpush-cove-i01-standard | 42 | 282 | 283 | native_terminated | win | 1 |
| fluidpush-glade-i01-standard | 42 | 135 | 136 | native_terminated | win | 1 |
| fluidpush-harbor-i01-standard | 42 | 137 | 138 | native_terminated | win | 1 |
| fluidpush-inlet-i01-standard | 42 | 320 | 321 | native_terminated | win | 1 |
| fluidpush-rapids-i01-standard | 42 | 156 | 157 | native_terminated | win | 1 |
| fluidpush-reef-i01-standard | 42 | 691 | 692 | native_terminated | win | 1 |
| fluidpush-shoal-i01-standard | 42 | 201 | 202 | native_terminated | win | 1 |
| fluidpush-sound-i01-standard | 42 | 186 | 187 | native_terminated | win | 1 |
| fluidpush-strait-i01-standard | 42 | 213 | 214 | native_terminated | win | 1 |

Compare runs under matching conditions. Average valid repeats within each family and weight families equally. A complete result requires all planned trials. Keep incomplete runs out of the ranking. Equal scores share rank. The smoke sample above is not a suite score.

## Reproduction

Run from the repository root with the benchmark prerequisites installed.

```sh
python ci_checks/check-games.py
harbor run --game-suite fluidpush --standard --for-agent-type coding --list
harbor run --game-suite fluidpush --standard --family delta --family arc --family bay --family cove --family glade --family harbor --family inlet --family rapids --family reef --family shoal --family sound --family strait -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```
