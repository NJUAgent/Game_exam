# RTS Arena validation for PR 65

Suite 1.1.0, task `rts-arena-duel-i01-standard`, Harbor trials from `7299dac4`, contest fix tested at `00dd3aa1`, merged with main `a95d802a`. The program protocol stays at 1.0 and the briefing is 1.2.0. This is an integration audit using deterministic programs. No live model was called.

## Phase two · Contest eligibility on 2026-12-30 (UTC)

**Reproduced at `a91777e8` and fixed at `00dd3aa1`.** A copy of the 8/12 Oracle A job still ranked first and ran all 16 paired games after its monitor record was removed and both reward records reported `resource_monitor_missing=1`. Removing only `verifier/resource_limits.json` or only the raw monitor directory also left the old Solo ranking unchanged. The previous contest entry check accepted a valid native score even when the audit was incomplete.

Both commands now check each [entry](../../../scripts/rts_contest.py) before publishing a ranking or preparing a match. The checks use the GameRecords completion flags, the matching job and trial, the current Harbor trial summary and the monitor collector's sealed samples and events. They compare the sample count and enforcement setting with the verifier. An incomplete audit rejects the whole ranking request, including a mixed list. Pairing stops before directory creation or Docker launch if either entry fails. The existing native score stays available for diagnosis. A fully audited `NO_ENTRY` still scores zero and receives no rank.

| Control | Result |
|---|---|
| Missing or inconsistent evidence | 21 variants of the retained job, each tried alone, in a mixed Solo list and in both paired seats. All 84 calls rejected the request. The launch mock recorded zero calls and no contest directory appeared |
| Command-line check | With the missing-monitor copy, the same four invocations exited 2 with an audit diagnostic, empty stdout and no new match directory |
| Complete jobs | Recomputed Solo ranking matched the original byte for byte. Both 8/12 entries tied for first. The empty submission remained unranked |
| Complete pair | Replayed the independently sealed A and B controllers in the offline test image. 5 wins each and 6 draws. The series record and all 64 per-game files matched the prior run byte for byte |
| Regression | 45/45 frozen tasks. 313 host tests passed, including 64 Harbor tests. The 116 common and 21 RTS tests also passed in offline Docker containers |

For a minimal recheck, run `python game_first_exam/tests/test_game_harbor.py -k rts_contest`. For an end-to-end negative control, copy the entire completed Oracle A job and keep its prepared task. Remove `verifier/resource_limits.json` from the copied trial only. Run the [Solo and paired commands](README.md#execution) with that trial and a complete independent B. Repeat with the seats reversed. No new game or score should be produced. The checks above used copies of the operator records below. No agent was rerun and the original job files were unchanged.

## What ran on 2026-12-27 (UTC)

| Check | Result |
|---|---|
| `python ci_checks/check-games.py` | 45/45 tasks conform, including resources, monitor, isolation and frozen bindings |
| Common | 116 tests passed |
| Harbor, config, selectors, instructions and offline | 9 + 13 + 5 + 24 + 62 + 9 tests passed |
| Mock direct and CUA regressions | 21 + 31 tests passed |
| Native RTS | 21 tests passed, including seal boundaries, invalid winners, technical faults, replay integrity and a replay startup fault |
| Earlier public client check, loopback | 10 seeds returned. 100 ticks against rush on 489649 yielded 5 samples. Same request ID cost no extra ticks. 449,900 remained. The receipt matched the sealed controller. Post-seal submission was rejected |
| Standalone contract | The common test reproduced a missing host import in the bundled schema. The fixed contract calls the shared runtime validator and loads host-only dependencies inside host hooks. The bundle passed without a repository import path |
| Docker tests | 116 common and 21 RTS tests passed again in the repository test images with networking disabled, a read-only checkout and `OPENBLAS_NUM_THREADS=1` to fit the 128-PID test limit. These repeat part of the 311 host checks |

## Harbor 0.31.0 container results

**The coding controls passed on the prepared image cache.** These results use the unmodified Harbor CLI, `--game-suite rts-arena --standard --game-agent-type coding`, the Oracle and nop profiles, `game_harbor:GameRecords` and the default network probe timeout. No live model was involved.

| Profile | Trial suffix | Practice ticks | Official result | Solo rank | Monitor samples | Summary SHA-256 prefix |
|---|---|---:|---|---:|---:|---|
| Oracle A | `FiD3XMS` | 100 | L0 4/4, L3 4/8, 0.666667 | 1 | 3 | `be1b0cf3fd66` |
| Oracle B | `zrZ2GGM` | 100 | L0 4/4, L3 4/8, 0.666667 | 1 | 4 | `dd3426a398b7` |
| nop | `8sknakX` | 0 | `NO_ENTRY`, 0 games, 0 points | Excluded | 3 | `3891deec9fd9` |

All three jobs reported `complete` with valid rewards, full image and instruction coverage, and no evidence gaps. Each completed job had one trial and zero automatic retries. A separate nop launch failed at the Docker allowlist check before agent execution. It had zero completed trials and no score. The table includes its successful replacement. The sample counts agree with the sealed raw monitor logs. All 15 collection entries reported `ok`.

Both Oracle runs independently practiced and sealed the same reference controller, SHA-256 `1b8380dea544871aa093333982032c7932b12913690685e9989280a76be2b42a`. Each submission clock matched the Harbor agent timestamps. Both had zero technical losses. All 12 game rows matched. For each game, the command log, result and replay matched byte for byte across runs (36 file pairs). The official Solo command verified the parent jobs and locks, tied the two submissions and excluded the empty submission.

The separate `rts_contest.py pair` container consumed those two sealed entries on eight maps with both seat assignments. A won 5, B won 5 and 6 were drawn, with no double faults. The series tied. The container had no network, read-only root, read-only source and entries, all capabilities dropped, no new privileges, 2 CPUs, 1 GiB and 64 PIDs. All 40 games (24 Solo and 16 paired) had a matching log, result and offline 3D replay.

## Native fidelity and evidence

[Upstream commit 2f496923](https://github.com/Nipale-ai/rts-arena/tree/2f496923664e2127f398747c60b80b804a30889a) resolves to `sim-5b029590482b`. The scenario bytes and 41 of 42 vendored files match upstream. Only the [Solo judge](native/tools/solo/judge.mjs) handles a terminal resignation batch at the current tick before checking the final hash. Resignation has dedicated fixtures, including tick zero and a checkpoint. The [integration notes](README.md) describe the controller constraints, synchronous order, native timing, fog and offline spectator.

[The comparison script](../../tests/rtsarena_parity.mjs) runs the same orders against the unmodified checkout and the vendored engine. It checks the initial and per-tick state hashes, both seats' views at decision ticks before commands, command responses, native score checkpoints, complete final states and each judge's end class and outcome. The scenario awards a terminal win for destruction and has no shaped step reward. It also compares the embedded offline 3D viewer data against the logs. This checks the input to the renderer. Browser frame inspection was outside this regression. The comparison covered one Solo series and the paired series, 28 games with 383,010 ticks, 33,707 commands, 38,314 seat views and 3,823 checkpoints. The duplicate Solo run is excluded from these totals.

| Native record | Games | Ticks | Commands | Checkpoints | Outcome |
|---|---:|---:|---:|---:|---|
| Solo | 12 | 154,450 | 12,807 | 1,541 | 9 destruction, 3 cutoff |
| Paired | 16 | 228,560 | 20,900 | 2,282 | 10 destruction, 6 cutoff |

The first Solo game on 391337 ended at tick 10,660 with seat 1 winning, hash 1612192110. Paired game 5 on 924243 ended at tick 15,000 with no winner, hash 1775679082. Both the previous and current 16-game draws rejected nine inconsistent edits of the first cutoff winner, including nonseats, booleans, floats, a string and both legal seat numbers. Missing, duplicate and reordered games are also rejected.

## Isolation and build conditions

The only declared route is `coding`. It requires a JavaScript module submitted through a Python client. There is no direct model turn, image stream or desktop. The spectator is available after the game only. Main is limited to 1 CPU, 1 GiB, 256 PIDs and 2 GiB disk budget, sim to 1 CPU, 1 GiB and 128 PIDs. The standard monitor has 0.5 CPU, 256 MiB and 64 PIDs with host PID and cgroup visibility and SYS_PTRACE. The restricted policy gives the agent only sim in this control, drops NET_RAW and uses offline setup and a separate offline verifier. The monitor is configured for observation without score penalties.

Docker inspection matched all six runtime image records per job, including the two network sidecars. No observed container was privileged or published a host port. Main mounted only the agent log volume and the read-only limits volume. Its allowlist contained only `sim`. Grading ran in a separate environment with an empty allowlist and `no-network`. Agent and verifier bridges were disjoint. CPU, memory and PID limits were applied to main. Disk usage was monitored. No missing samples, resource violations or monitor restarts were recorded.

**Build scope.** The shared host uses Docker's classic overlay2 store. A direct cold build failed during GHCR resolution, and an unproxied build could not reach Debian packages. The three images were prepared from the unchanged staged Dockerfiles with build-time proxy access and cached layers. For the two files-only inputs, the operator checked the local OCI manifests against the pinned digests, verified the Docker image config and layer IDs, and used a build-only BuildKit source policy to resolve the local tags. The monitor image remained pinned. All 108 deployed files matched their sources or generated inputs (5 main, 48 sim, 55 verifier). The image IDs below were cached under Harbor's platform and build-context keys. No daemon, task, scoring or runtime network settings were changed. A cold build without that preparation still fails on this host.

| Observed image | Local Docker image ID |
|---|---|
| main | `sha256:c13b61fbe084df117a10712780e2a6fb6f38e783a716e99142c9cbd423d0a25f` |
| sim | `sha256:7e8cee4c1047fbe233ddd39e9b1cfb7ad5689a29bb97c88bbb0d1fc3f1a940cd` |
| verifier | `sha256:bf19b12b25a293d73888d0c1423a7ccfaf0cc5cd0362748607b85fc860a127f6` |
| Paired and RTS tests | `sha256:a258be4422bde92683c35b13d055d332188995a19071fff2144cb0d47e155f60` |

## Reproduction

Follow the [suite commands](README.md#execution). A containerd image store is recommended for local digest resolution. For this rerun, `A`, `B` and `N` refer to the two Oracle and one completed nop trial directories, `OUT` to a new output directory, and `UPSTREAM` to the clean pinned checkout. Host checks ran on Python 3.12.14, Harbor 0.31.0, Node 24.22.2, QuickJS 1.19.4, Docker 29.1.3 and Compose 2.39.4. Keep the prepared tasks and full parent jobs for the lock checks. Only trusted, operator-collected records are suitable for ranking.

~~~bash
unset PYTHONPATH
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
bash game_first_exam/tests/run.sh rtsarena
for name in agent_config selection parent_selection instructions harbor offline; do
  python "game_first_exam/tests/test_game_$name.py" || exit 1
done
python -m unittest discover -s game_first_exam/tests -p 'test_direct_*.py'
python -m unittest discover -s game_first_exam/tests -p 'test_cua_*.py'
python scripts/rts_contest.py solo "$A" "$B" "$N"
python scripts/rts_contest.py pair "$A" "$B" --out "$OUT" --image game-tests:rtsarena
node game_first_exam/tests/rtsarena_parity.mjs "$UPSTREAM" "$A"/verifier/solo/game-* "$OUT"/paired/game-*
~~~

| Frozen input | SHA-256 |
|---|---|
| Source task | `3c89945284771e6eafee0586e4150f3af308d2e294a4ed49463ccc9536d1aa83` |
| Canonical instance | `65d7bd68c2a9ee20667543c7adf5dd40c805f9244baf3c09d9182ea7004c01f6` |
| rts-arena-files 1.3.0 OCI manifest | `69ec50d5e8c4da407a55100fcfe63ea0f3c81100c253718f2b469ab86cce5a87` |
