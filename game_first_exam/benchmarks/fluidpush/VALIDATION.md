# Push Back verification

## Cross-platform replay

The same 12 opening hashes matched on Linux arm64 and amd64. The particle paths can still diverge. On `arc`, applying the same drags produced matching state hashes at step 1 and different hashes at step 2. The earlier amd64 checks covered every opening but only a subset of complete solutions.

Seven fixed routes ended before the water reached the exit on amd64. The revised reference programs use the public observations to correct those routes. The original JavaScript, shaders, input cadence, opening fingerprints, contact test, time limits and decision limits are unchanged.

| Board | Earlier amd64 route ended at step | Revised amd64 win | arm64 win | Correction |
| --- | ---: | ---: | ---: | --- |
| strait | 213 | 214 | 213 | Guide the leading five samples to the exit. |
| rapids | 156 | 174 | 156 | Aim at the leading group beyond the bend. |
| glade | 135 | 132 | 135 | Check how far the leading edge has travelled before turning. |
| cove | 282 | 258 | 282 | At step 95, losing a particle signals a different current. Take the inner bend and turn before the triangular wall. |
| sound | 186 | 198 | 186 | Recompute the drag towards the exit until contact. |
| shoal | 201 | 218 | 201 | Keep steering the leading samples as the group breaks up. |
| reef | 691 | 686 | 691 | Observe the yellow key at step 145. If it trails the turn, track the keys, open the barriers and brake the current before the last descent. |

The Linux amd64 runs used the native simulator and public HTTP client in Docker under emulation. Linux arm64 used Harbor 0.31.0. Each platform cleared all 12 boards from their original openings, with the same success criterion. The losing control exhausted its green particles at step 27 on amd64 and step 26 on arm64. Both controls scored zero. Use one architecture for all participants in a comparison.

Two diagnostics informed the final checks. Selecting the `cove` route by centroid sent both platforms into the same turn and lost on arm64 at step 283. The final selector uses the surviving sample count. In a heavily concurrent emulated run, `shoal` took 365.9 seconds, over its 360-second budget. A one-CPU retest with less contention finished in 165.6 seconds. The limit was unchanged.

## Entry points

| Observation | Action | Clock | Agent types | Tasks |
| --- | --- | --- | --- | ---: |
| native-state-v1 | text | action-stepped | coding | 12 |

The coding entry runs a program against the public GameClient. The program reads the current observation, submits an action with the expected step and stops on done. The simulation advances on accepted actions. The session budget also covers planning, service startup and tool calls. Only the listed routes match the verified observation and action contracts. The viewer recording is not a live input device.

## Checks

- Merged upstream `a95d802ad086`. `python ci_checks/check-games.py` passed, including the frozen image, monitor, resource and verifier checks.
- Harbor 0.31.0 discovered all 12 tasks. The coding instruction preview selected `instruction.md`. Harbor integration tests passed.
- The Oracle used the same public interface as a coding controller. The agent could reach only the simulator. The independent verifier had no network. Runtime image IDs and Docker isolation records were checked. The monitor recorded the main container with no reported limit violation. Monitoring used the default report-only setting.
- Each result below matched the source task digest, terminal event, step count, reward sum and independent grade. Each recording contained the opening frame plus one frame per decision. No model was called.

| Oracle task | Seed | Steps | Frames | Ending | Metric | Score |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| fluidpush-bay-i01-standard | 42 | 97 | 98 | native_terminated | win | 1 |
| fluidpush-inlet-i01-standard | 42 | 320 | 321 | native_terminated | win | 1 |
| fluidpush-arc-i01-standard | 42 | 167 | 168 | native_terminated | win | 1 |
| fluidpush-strait-i01-standard | 42 | 213 | 214 | native_terminated | win | 1 |
| fluidpush-rapids-i01-standard | 42 | 156 | 157 | native_terminated | win | 1 |
| fluidpush-glade-i01-standard | 42 | 135 | 136 | native_terminated | win | 1 |
| fluidpush-cove-i01-standard | 42 | 282 | 283 | native_terminated | win | 1 |
| fluidpush-delta-i01-standard | 42 | 87 | 88 | native_terminated | win | 1 |
| fluidpush-sound-i01-standard | 42 | 186 | 187 | native_terminated | win | 1 |
| fluidpush-harbor-i01-standard | 42 | 137 | 138 | native_terminated | win | 1 |
| fluidpush-shoal-i01-standard | 42 | 201 | 202 | native_terminated | win | 1 |
| fluidpush-reef-i01-standard | 42 | 691 | 692 | native_terminated | win | 1 |

Compare runs under matching conditions. Average valid repeats within each family and weight families equally. A complete result requires all planned trials. Keep incomplete runs out of the ranking. Equal scores share rank.

## Reproduction

Run from the repository root with the benchmark prerequisites installed.

```sh
python ci_checks/check-games.py
harbor run --game-suite fluidpush --standard --for-agent-type coding --list
harbor run --game-suite fluidpush --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```

The [renderer and replay instructions](README.md) cover both Linux architectures and the negative control.
