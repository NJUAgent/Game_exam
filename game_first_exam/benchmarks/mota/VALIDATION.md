# Magic Tower 50 verification

The `mota` 4.1.1 suite contains one campaign, `mota-finale-i01-standard`, seed 42. Checks used Harbor 0.31.0 and upstream main `a95d802ad086`. The test controller used the coding entry and the same public enum actions as an agent. Each accepted action advances a decision. Planning counts toward the 1,800-second session. The symbolic replay is a spectator view.

## Release and build

A fresh fetch from the previous build URL produced release 7988. Four of six SHA-256 checks failed, including `main.js`. A cached Docker ADD can mask the problem. The [preparation steps](README.md#prepare-release-5184) require an authorized release 5184 snapshot. Public CI can test the lock and verifier without the snapshot. Native CI needs `MOTA_5184_BASE_URL`.

- The local asset image digest starts with `646d4fdbb706`. The adapter image is `mota-files-0.4.2` at `189684288f9a`. All four build recipes (agent, simulator, verifier, native tests) built without layer cache.
- Compared the shared OCI builder to main. All ten existing archives and manifests were byte-identical. Preflight passed for the 44 tasks in the eight existing suite lists.
- Ran `python ci_checks/check-games.py`, coding discovery and instruction preview, 116 common tests, 57 Harbor integration tests, five offline checks and seven native tests. The example turn was legal and changed the initial facing direction.

## Campaign and controls

The native H5 replay queue and the adapter agreed on 1,500 states including the opening and 77 menu stops. This checks the headless game logic. The shim advances virtual timers and the opening and final menu choices are constrained as described in the instructions.

| Controller | Settlement | Decisions | Decoded frames | Score |
| --- | --- | ---: | ---: | ---: |
| Reference, run 1 | True HP ending, 41,477 HP | 1,499 | 1,500 | 1 |
| Reference, run 2 | True HP ending, 41,477 HP | 1,499 | 1,500 | 1 |
| Turn in place | Floor 1 at step limit | 1,850 | 1,851 | 0 |

The two reference runs have identical actions, rewards and state fingerprints. The negative control uses the same instruction. Each recording includes the initial frame. The trace digest on both wins starts with `305efe967567`. Run `bash game_first_exam/tests/benchmarks/mota/verify_harbor.command` to check the reference and control separately.

## Isolation, boundaries and scoring

- The running agent had no simulator data, engine files, Docker socket or shared verifier output. The restricted network permits the simulation service. The separate verifier runs offline. The trials reported resource samples and no limits violations.
- A controlled clock exercised 1,799.999, 1,800 and 1,800.001 seconds. Retrying after a lost response did not double-step. An engine failure invalidated the run. A true ending on step 1,850 earned 1. Reaching the cap one action short earned 0.8. Reaching floor 5 earned 0.065306.
- The offline verifier checks the native outcome, floor history, step rewards and simulator trace. Nine altered records per Harbor trial were rejected, including a changed score in both terminal copies, missing evidence, swapped steps and edited actions. The verifier trusts the isolated simulator and does not run a second game.
- The sole task has weight 1. A peak of floor 26 without the ending yielded 20/49. Incomplete or invalid results could not produce a complete score. Duplicate tasks and non-finite values were rejected. This is a single-player suite without seat changes or a league.
