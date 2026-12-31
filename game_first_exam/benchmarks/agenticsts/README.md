# AgenticSTS: Harbor standard integration

Pinned source: [AlayaLab/AgenticSTS](https://github.com/AlayaLab/AgenticSTS), commit `e93a7b166b0c4b8721bd802d1e9d6731eecbffcf`. Game: purchased Slay the Spire 2 v0.111.1, compatibility Mod 0.5.5-gameexam.3. No proprietary game assemblies or Steam credentials are distributed.

## Current evidence

Native Silent/A0 startup, stable read-only observations, map entry, card damage, complete enemy-turn waits and native losing GameOver were exercised against the real engine. Ten initial states were frozen before model evaluation; repeating the first seed produced the same initial fingerprint. HTTP safety and five-condition contract tests pass. All 94 repository tasks pass static suite, content, protocol, resource and isolation checks. The actual Harbor oracle chain also passed: native losing GameOver after 11 accepted commands, trusted collection and separate verifier with result_valid=1 and zero infrastructure/environment errors. The model API has been exercised in a separate smoke trial; the 50-game main experiment is not yet complete. Model outcomes remain outside this repository.

## Five migrated conditions

Each suite contains ten tasks, using the same ten private native seeds and initial states across conditions. `seed=0` is a preinitialized-run sentinel, not the actual native seed. The trusted run identity and initial snapshot are checksum-bound. The operator supplies the private seed registry; a task attaches to exactly one initialized run and cannot reset it.

| Condition | Supplied scaffold | Frozen L5 | Frozen L4 |
|---|---|---|---|
| baseline-strict | None | None | None |
| prompt-only | Compact decision frame | None | None |
| mode-a | Same frame | Official hand-authored seeds | None |
| mode-b-frozen | Same frame | Five previously filled templates | None |
| full-frozen | Same frame | Same hand-authored seeds as mode-a | Historical Silent episodes |

These are explicit Harbor migrations, not exact paper-agent reproductions. Native Harbor coding agents retain their own tool conversation, code execution and working notes in every condition; the original conversation manager, model router and automatic memory-writing pipeline are not used. L5 retrieval supplies at most two skills, each capped at 2,500 characters. L4 supplies at most two matching historical episodes, each capped at 1,400 characters. No current-experiment postrun writes or cross-trial agent state are provided.

The hand-authored snapshot contains eight skills from core seed files and the Silent guide. The template snapshot freezes five `stub_filled` records from the released mode-b-fixed-2026-05-04 archive, including original templates subsequently superseded in that archive; later evolved replacements are excluded. L4 contains compact Silent combat, event and route records, retaining the latest two per kind/key and retrieving by current public enemy/event/act. See `assets/SOURCE.json`. These are released historical materials, not recovered exact historical Table-2 stores. Some material predates game v0.111.1; native observations take precedence. Report each condition separately.

## Trusted deployment

The commercial game and Steam client run on an operator-controlled Linux GPU host. A fixed host Unix transport forwards only to 127.0.0.1:8128. Set `RCB_STS2_SOCKET` to the absolute path of `native.sock` in a directory owned by the operator with mode 0700. Only the trusted simulator mounts the socket, read-only. Agents get neither this mount, native assets, desktop access nor the raw Mod API. Agent and sidecar use normal Harbor networking. The adapter restricts the native endpoint to loopback and gameplay routes; console, reset, new-run and save/load commands are filtered. The game process has debug actions disabled. The verifier remains separate with no network.

The host initializes the native seeded Silent/A0 run before starting each Harbor trial, restoring the same complete frozen native profile, including run history, preferences and progress backups. The compatibility patch uses the engine's `DebugSeedOverride` only for pre-run initialization; no seed-setting action is exposed. The patch also updates renamed native types/properties and prevents reading the event synchronizer before a run exists. Automatic SSE polling is disabled for this HTTP deployment; state reads are explicit. Native game rules, rewards and termination are unchanged.

This deployment is serial and requires an external licensed engine, private seed registry, compatible compiled Mod, host GPU/display and Unix transport. It is not a redistributable all-in-one game image. Native engine CPU/GPU usage is outside the agent/HTTP cgroups; container monitor caps do not claim to cover that external engine.

## Scoring and recording

Primary score is binary native victory. Death, an unfinished run or public budget exhaustion scores zero. Infrastructure/engine faults are invalid trials, not game losses. The native HTTP API supplies no RL reward; incremental reward is zero. Floor and paper-style derived terminal score are separate diagnostics. The historical paper floor-to-boss proxy may not exactly describe newer game layouts and is not the primary metric.

End-turn acknowledgements can precede enemy animations. The adapter polls reads, never replays POST, and waits for two identical actionable states. Initial fingerprints are snapshot hashes, not full native RNG checkpoints. Public draw piles omit position indices and sort unordered contents. Opening a chest additionally waits until the native proceed button enables; v0.111.1 exposes the relic collection about two seconds earlier. The upstream has_relic_been_claimed flag actually mirrors that button, so it is omitted from public observations. Failed pre-fix attempts are environment-invalid and excluded from the main experiment.

Harbor owns configs, locks, agent logs and results. Derived reports never overwrite them. The trusted host records each trial's game window to H.264 MP4; videos and per-condition demo indexes live outside Git and bind condition, task, native run hash and Harbor trial path. The protocol-only reference policy deliberately reaches a native loss; it is not a winning oracle or model result.

## Licenses

Independent HTTP adapter and retrieval implementation use the repository license. Upstream agent seed material: Apache-2.0; released historical data: CC-BY-4.0, with license copies in `assets/`. The Mod compatibility patch is derived from AGPL-3.0 code; its source diff and license are in `patches/`. Commercial game assets are separately owned and never included in these images.

Native profile revision 2 freezes the entire modded profile: run history influences boss selection even with the same seed. The original ten sampled seeds are retained; initial state hashes were recaptured under the complete common profile after earlier environment-invalid attempts. Each previous live profile is archived before restoration. No game outcomes were used to select replacement seeds. Suites use version 0.2.0.

Trusted deployment resume: Steam cloud synchronization was observed replacing the restored progress file at startup and changing the boss. `EvaluationSaveIsolation` replaces the already initialized save managers' storage references with the native `GodotFileIo` backend only when `STS2_GAMEEXAM_LOCAL_SAVES=1`; loaded settings and all native game rules are preserved. The trusted controller enables this flag before every run. This disables cloud reads/writes for that process without changing the account-wide Steam setting. Three no-model starts (same seed twice, another seed once) matched the existing frozen initial hashes. The first three v5 results retain their original deployment provenance; later trials record the local-save deployment amendment separately. Historical Harbor records are unchanged.

## Native completion revision, 2026-12-14

The previous runtime could publish a state after the action executor became
empty but before a played card left the native Play pile. This produced a late
discard-state drift, which is an invalid environment attempt, never a loss.
Mod 0.5.5-gameexam.3 adds a native play-pile readiness signal. See native_mod/.
All ten original native initial hashes remain identical. The Python adapter,
observation profile, prompts, contexts, budgets and seeds are unchanged.
Task version bindings and files image are updated; historical records and old
task digests are retained separately. Cross-revision timing must be labeled.

Mod 3 native Harbor acceptance subsequently passed with a real native terminal,
trusted collection, decoded video and independent verifier. The full standard
suite/common/Harbor/contract regressions passed. Formal continuation keeps all
11 prior valid results and schedules only the missing 39 cases, preserving
videos, per-condition win rates, elapsed times and token/cache usage.

## Long native transition guard, 2026-12-14

A real end_turn required about 54 seconds to finish native animations on the
software renderer. The host handed off after 20 seconds; the old adapter's
30-second guard expired before two identical actionable reads could complete.
The read-only guard is now 120 seconds. POST is still sent once, readiness and
run-identity/drift checks are unchanged; agent wall/action budgets, seeds and
contexts are unchanged. Native rules are unchanged. Timing revisions must be
reported separately. The invalid baseline-strict i04 attempt is retained.
