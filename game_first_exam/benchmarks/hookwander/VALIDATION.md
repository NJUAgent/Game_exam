# Wander 2.0 verification

## Changes for review

The previous adapter could select an island or set an absolute bearing, always
advanced 18 ticks and ended the trial on the first fall. This revision uses
the original camera, WASD, Space, Shift, relative mouse movement, ray casting
and checkpoint respawns. The controller chooses a hold from 1 to 60 ticks.
The only observation is the 640 × 360 RGB screenshot. No helper points the
camera, selects a surface or checks a target for the controller.

The [integration notes](README.md) describe the browser clock, simulated
pointer capture, terrain seed and setup inputs. The [task list](../../tasks/hookwander/README.md)
covers seven individual segments and five longer routes on the same course.
The score is the fraction of required crystals activated in order. The
start does not count. A fall preserves progress. Each task has equal weight.
Version 1 used different inputs and binary objectives. Its scores do not
transfer to this version.

## Original page comparison

The reference harness loads the pinned js13kGames HTML, isolates the audio
random stream, seeds terrain at 42 and advances the original animation loop
one tick at a time. The page and adapter both acknowledge pointer capture
in headless Chromium. The reference run uses the original keyboard handlers
and relative mouse listener. The adapter batches simulation between renders.
Both executions are independent of the controller.

The full route took 97 commands and 4,192 ticks. First contacts with crystals
1–7 occurred at ticks 162, 464, 681, 1003, 1571, 2634 and 4183. For all 12
tasks, all 373 decisions and 12 openings matched the original route. The
checks compared position, velocity, camera rotation, movement flags, charge,
checkpoint contacts, respawns, credited progress, reward and ending. All
385 decision images matched pixel for pixel within each comparison, both
before encoding and after decoding the client PNG. The same check passed
locally and in the offline Docker test image. Audio playback and interactive
browser latency were outside the comparison.

A separate 14-command test reached the first crystal, fell, respawned at
checkpoint 1 and continued. The independent grade remained 1/7. Tests
also rejected absolute commands, malformed controls, altered hit times,
duplicate checkpoints and inconsistent shares.

## Harbor 0.31.0

The branch includes upstream `a95d802ad086`. Static checks passed for all
56 tasks on the branch. The 57 Harbor integration tests, 116 common tests
and five Wander unit tests passed. Task discovery listed all 12 coding
entries. The instruction preview selected `instruction.md`. Each route
used the public GameClient and one live simulator. No model was called.

The restricted controller could reach only the simulator. The independent
verifier had no network. The resource monitor ran in report-only mode and
recorded no limit violations. Runtime image IDs, isolation, source task
digests, opening fingerprints, input sequences, native ticks, final events,
recordings and independent scores were checked. All 13 videos decoded at
640 × 360 with one initial frame and one frame per accepted command.

| Family | Input | Decisions | Native ticks | Recorded frames | End reason | Share |
|---|---|---:|---:|---:|---|---:|
| [ledge](../../../docs/demos/hookwander/ledge-win.mp4) | Reference | 8 | 162 | 9 | `policy_stop` | 1 |
| [ravine](../../../docs/demos/hookwander/ravine-win.mp4) | Reference | 8 | 331 | 9 | `policy_stop` | 1 |
| [needle](../../../docs/demos/hookwander/needle-win.mp4) | Reference | 4 | 195 | 5 | `policy_stop` | 1 |
| [viaduct](../../../docs/demos/hookwander/viaduct-win.mp4) | Reference | 8 | 325 | 9 | `policy_stop` | 1 |
| [archipelago](../../../docs/demos/hookwander/archipelago-win.mp4) | Reference | 12 | 566 | 13 | `policy_stop` | 1 |
| [updraft](../../../docs/demos/hookwander/updraft-win.mp4) | Reference | 26 | 1058 | 27 | `policy_stop` | 1 |
| [spire](../../../docs/demos/hookwander/spire-win.mp4) | Reference | 31 | 1555 | 32 | `policy_stop` | 1 |
| [staircase](../../../docs/demos/hookwander/staircase-win.mp4) | Reference | 16 | 493 | 17 | `policy_stop` | 1 |
| [relay](../../../docs/demos/hookwander/relay-win.mp4) | Reference | 20 | 851 | 21 | `policy_stop` | 1 |
| [runway](../../../docs/demos/hookwander/runway-win.mp4) | Reference | 77 | 3504 | 78 | `policy_stop` | 1 |
| [summit](../../../docs/demos/hookwander/summit-win.mp4) | Reference | 66 | 2637 | 67 | `policy_stop` | 1 |
| [vault](../../../docs/demos/hookwander/vault-win.mp4) | Reference | 97 | 4192 | 98 | `policy_stop` | 1 |
| [ledge](../../../docs/demos/hookwander/ledge-loss.mp4) | Idle | 36 | 2160 | 37 | `step_limit` | 0 |

## Reproduction

Use the [local setup](README.md#local-setup) for the browser tests.
From the repository root with Docker and the project environment active, run

```sh
python ci_checks/check-games.py
harbor run --game-suite hookwander --standard --for-agent-type coding --list
harbor run --game-suite hookwander --standard --family ledge -a codex --show-instruction
python game_first_exam/tests/test_game_harbor.py
bash game_first_exam/tests/benchmarks/hookwander/verify_harbor.command
```
