# RTS Arena validation for PR 65

Suite 1.1.0, task `rts-arena-duel-i01-standard`, source code `4e449222`, merged with main `a95d802a`. The program protocol stays at 1.0 and the briefing is 1.2.0. This is an integration audit using deterministic programs. No live model was called.

## What ran

| Check | Result |
|---|---|
| `python ci_checks/check-games.py` | 45/45 tasks conform, including resources, monitor, isolation and frozen bindings |
| Common | 116 tests passed |
| Harbor, config, selectors, instructions and offline | 9 + 13 + 5 + 24 + 62 + 9 tests passed |
| Mock direct and CUA regressions | 21 + 31 tests passed |
| Native RTS | 21 tests passed, including seal boundaries, invalid winners, technical faults, replay integrity and a replay startup fault |
| Public HTTP client, loopback | 10 seeds returned. 100 ticks against rush on 489649 yielded 5 samples. Same request ID cost no extra ticks. 449,900 remained. The receipt matched the sealed controller. Post-seal submission was rejected |
| Developer program, no submission | NO_ENTRY, zero wins, unranked |
| Native Solo, reference boom | L0 4/4, L3 4/8, 8/12 = 0.666667, no technical losses |
| Native paired, two independent seals of boom | 16 games on eight maps with seat swaps. A 5 wins, B 5 wins, 6 draws, 0 double faults. Tie |

The two native rows used the server-side practice, seal, tournament and replay code outside Harbor. The no-submission score is checked separately from native-lock ranking. The reference program SHA-256 is `1b8380dea544871aa093333982032c7932b12913690685e9989280a76be2b42a`. Updating a workspace file without an accepted submission cannot change the official controller.

## Native fidelity and evidence

[Upstream commit 2f496923](https://github.com/Nipale-ai/rts-arena/tree/2f496923664e2127f398747c60b80b804a30889a) resolves to `sim-5b029590482b`. The scenario bytes and 41 of 42 vendored files match upstream. Only the [Solo judge](native/tools/solo/judge.mjs) handles a terminal resignation batch at the current tick before checking the final hash. Resignation has dedicated fixtures, including tick zero and a checkpoint. The [integration notes](README.md) describe the controller constraints, synchronous order, native timing, fog and offline spectator.

[The comparison script](../../tests/rtsarena_parity.mjs) runs the same orders against the unmodified checkout and the vendored engine. It checks the initial and per-tick state hashes, both seats' views at decision ticks before commands, command responses, native score checkpoints, complete final states and each judge's end class and outcome. The scenario awards a terminal win for destruction and has no shaped step reward. It also compares the embedded offline 3D viewer data against the logs. This checks the input to the renderer. Browser frame inspection was outside this regression.

| Native record | Games | Ticks | Commands | Checkpoints | Outcome |
|---|---:|---:|---:|---:|---|
| Solo | 12 | 154,450 | 12,807 | 1,541 | 9 destruction, 3 cutoff |
| Paired | 16 | 228,560 | 20,900 | 2,282 | 10 destruction, 6 cutoff |

The first Solo game on 391337 ended at tick 10,660 with seat 1 winning, hash 1612192110. Paired game 5 on 924243 ended at tick 15,000 with no winner, hash 1775679082. Both the previous and current 16-game draws rejected nine inconsistent edits of the first cutoff winner, including nonseats, booleans, floats, a string and both legal seat numbers. Missing, duplicate and reordered games are also rejected.

## Harbor 0.31 and isolation

The only declared route is `coding`. It requires a JavaScript module submitted through a Python client. There is no direct model turn, image stream or desktop. The spectator is available after the game only. Main is limited to 1 CPU, 1 GiB, 256 PIDs and 2 GiB disk budget, sim to 1 CPU, 1 GiB and 128 PIDs. The standard monitor has 0.5 CPU, 256 MiB and 64 PIDs with host PID and cgroup visibility and SYS_PTRACE. The restricted policy gives the agent only sim in this control, drops NET_RAW and uses offline setup and a separate offline verifier. The monitor is configured for observation without score penalties.

**Container acceptance remains open.** The standard build on the shared classic Docker image store could not resolve the local digest-only layers. The GHCR token request timed out. For diagnosis, the operator built local copies using cached Python/Node/QuickJS bases and the checked task files. The cached verifier used the repository copy of the monitor helper. These build substitutions were confined to the audit host. No registry tag or network policy was relaxed in the task.

The 0.31 launcher recorded the coding route, restricted network, native job lock and trial lock for the Oracle profile. The Docker kernel probe then timed out at the default 30 seconds. A host-only retry waited 420 seconds for the same probe and still failed closed before agent execution. A separate disconnected run of the already present Alpine probe image also timed out after 120 seconds (exit 124). There is no completed Harbor trial, runtime network or mount capture, resource sample, or separate-container grade in this run. A successful Oracle and no-entry run on a healthy containerd-backed Docker host with monitor evidence are required for runtime sign-off. No trial was assigned a score for these startup failures.

## Reproduction

Use the [suite commands](README.md#execution) on a Docker daemon with a containerd image store. Host checks ran on Python 3.12.14, Harbor 0.31.0, Node 24.22.2, QuickJS 1.19.4, Docker 29.1.3 and Compose 2.39.4. Keep the prepared tasks and full parent jobs for the lock checks. Only trusted, operator-collected records are suitable for ranking.

~~~bash
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
bash game_first_exam/tests/run.sh rtsarena
for name in agent_config selection parent_selection instructions harbor offline; do
  python "game_first_exam/tests/test_game_$name.py" || exit 1
done
python -m unittest discover -s game_first_exam/tests -p 'test_direct_*.py'
python -m unittest discover -s game_first_exam/tests -p 'test_cua_*.py'
node game_first_exam/tests/rtsarena_parity.mjs "$UPSTREAM" "$A"/verifier/solo/game-* "$OUT"/paired/game-*
~~~

| Frozen input | SHA-256 |
|---|---|
| Source task | `3c89945284771e6eafee0586e4150f3af308d2e294a4ed49463ccc9536d1aa83` |
| Canonical instance | `65d7bd68c2a9ee20667543c7adf5dd40c805f9244baf3c09d9182ea7004c01f6` |
| rts-arena-files 1.3.0 OCI manifest | `69ec50d5e8c4da407a55100fcfe63ea0f3c81100c253718f2b469ab86cce5a87` |
