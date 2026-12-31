# Neural MMO 2.0 — native Harbor integration

The five native 2.1 competitive minigames are packaged separately in
[nmmo-minigames](../nmmo-minigames/README.md), with their own adapter, dependencies,
images and frozen suite. They do not upgrade or modify this 2.0.2 environment.

This suite integrates the official [NeuralMMO/environment 2.0 branch](https://github.com/NeuralMMO/environment/tree/685ea09d1cf24cbfd086b94c1041d7d071c10172),
package version **2.0.2**, commit `685ea09d1cf24cbfd086b94c1041d7d071c10172`.
It is a four-task **smoke/development subset**, not the NeurIPS competition,
paper's complete curriculum, training setup, or an official leaderboard reproduction.
The upstream README, engine, config, task API, observations and scripted agents
were inspected before implementing this adapter. Source/archive checksums and
license information are in `game_first_exam/benchmarks/nmmo/SOURCE.json`.
The official source archive is bundled unchanged and checked against its upstream
SHA256 before installation. Its MIT license is preserved in both the archive and
`LICENSE.upstream.txt`; no engine source is patched.

## Run

From the repository's normal Python 3.12 / Harbor **0.23.0** environment:

```bash
harbor run --game-suite nmmo --standard --list
harbor run --game-suite nmmo --standard --family exploration \
  -c configs/harbor/oracle.json --plugin game_harbor:GameRecords \
  --job-name nmmo-exploration-oracle
```

The second command requires Linux Docker and builds the independent simulator.
For a real coding agent, replace the oracle profile with an existing native
Harbor agent profile, configure credentials outside the repository and choose a
new job name. No new model gateway, model calls, image publication, or deployment
is part of local regression verification. `core` and `smoke` retain their existing
selection; `all` includes these four tasks through standard discovery.

## Frozen world and controlled population

All four tasks use the native `Small` preset with `AllGameSystems`: 64 players,
32 NPCs, 32-tile map center, native 16-tile border (64 by 64 full map), native
128-tick horizon and default health/resource/combat/progression/item/profession/
equipment/exchange/communication dynamics. Environment seeds are 44 and 45.
`map_id=1` selects the native terrain generator's first map; terrain generation
uses the upstream map-index logic, while world/resource/spawn randomness uses
the environment seed. Two seeds do not imply two different base terrain maps.

Player 1 is controlled through GameClient. Players 2–64 use the **unmodified
upstream `scripted.baselines.Melee`** controller, including its native access
to its own observations and environment RNG. All 64 entries of `PLAYERS` are
listed separately so the native spawn loader treats each seat as a one-player
team. This population policy is an explicit evaluation choice, not the paper's
learned opponent population. The `Combat` base class itself lacks weapon/ammo
configuration and is not used as a runnable opponent.

Each accepted client action advances exactly **one whole-world native tick**.
Other players and NPCs move through the native engine during that tick. Reads
do not call reset/step or advance RNG. The world pauses between actions. There
is no respawn, agent reset, extra action rollout, forced success termination,
or change to native reward. The native 2.0 API has **one `done` flag** for death
and horizon; both map to `Transition.terminated`. It does not expose a separate
Gymnasium truncation flag. A 128-decision public cap matches the native horizon;
native termination wins when they coincide. Harbor's independent wall-clock
limit is 1200 seconds, including coding, model calls and tools.

## Native tasks and score

| Family | Native task | Primary `task_score` | Success |
|---|---|---|---|
| survival | Default `OngoingTask(StayAlive)` | `max(0, native_return) / 128` | Player survives through native horizon |
| exploration | `Task(DistanceTraveled, dist=16)` | Native task `max_progress`, in [0, 1] | Native task completed |

Both families preserve every native reward increment and total return.
Survival gives +1 on each alive tick, and the engine overrides the death-tick
reward to -1. `OngoingTask.completed` becomes true on the first alive tick;
that flag **does not mean survival success**. Exploration measures Chebyshev
displacement from spawn, not the number of steps walked. Its reward can decrease
when moving back, and death overrides that tick's reward to -1. Maximum progress
is a native task statistic, not cumulative reward; completing a task does not
terminate the environment. An agent that stops early retains achieved progress.

The primary score's normalization and maximum-progress aggregation are this
integration's declared reporting choices. `family_macro/1.0.0` first averages
instances within each family, then averages families. Do not combine this score
with an official competition score or average incompatible raw native returns.
The verifier checks tick counts, native death/horizon flags, task completion,
reward history, return, score and frozen instance binding. It reads trusted sealed
sim evidence, never an agent-authored score; this is not cryptographic trajectory replay.

## Observations and actions

Only the native `to_gym()` observation for player 1 is serialized, including
local tiles/entities, own inventory, public market and action target masks.
Task progress and own reward are returned separately. `spec.columns` gives
native table field indices; `spec.actions` gives exact argument index bounds.
The objective is textual; the task embedding is the native default zero vector.
No global map, other players' views, RNG, internal fingerprints or private
scripted policy state is included in client responses.

The existing public protocol accepts string actions. The adapter decodes one
JSON object string into the native nested action dictionary. Actions retain all
enabled types and the engine's argument index conventions, rather than using
movement-only controls. Duplicate keys, unknown actions, wrong/missing arguments,
booleans in place of indices, and out-of-range indices are rejected before a tick.
Native invalid targets and failed preconditions still use the engine's original
ignore/no-op behavior. Masks are native guidance, not proof that an action succeeds.
The exact methods and encodings are in each task's `instruction.md`.

Audit fingerprints hash native datastore tables, environment RNG, tick, own
observation and metrics. They are a read-only audit projection, **not a full
checkpoint** of every native object or scripted policy cache. Audit video uses
an adapter-drawn player-local terrain view; it is not the external native 3D
client, and is not an additional model observation. Public deterministic seeds
make these fixtures reconstructible; they are not a secure hidden-world test.

## Isolation from LLM4CardGame

- Simulator: independent **Python 3.10** image with NumPy 1.23.3, Gym 0.23.0,
  SciPy 1.10.0 and Neural MMO 2.0.2. The normal Harbor/agent/verifier remains on
  Python 3.12. No Neural MMO dependency is added to host `pyproject.toml`, the
  existing `.venv`, RLCard requirements or card simulator images.
- Source images: `nmmo-files/0.1.1` and `nmmo-runtime-files/0.1.0` have independent
  hashes. The latter snapshots the existing common runtime source without a
  runtime code fork. Existing benchmark source image pins are preserved.
- Every adapter owns a unique temporary native map directory, regenerated by
  the unchanged native generator. No global working directory or RNG is changed.
  Cleanup removes only that adapter's temporary cache.
- Harbor's Compose project owns its sim/agent containers and monitor volumes.
  There are no fixed container names, published host ports, external volumes,
  host game mounts, or sim data volumes shared with the agent. The verifier is
  separate and network-disabled. `/srv`, `/data`, seeds, maps and reference
  trajectories do not enter the agent image.
- Running tasks depend only on their own frozen context and pinned files images;
  they never import host repository files. Reference actions remain in `solution/`.

The official 2.0 dependency stack predates Python 3.12. Installing it into the
card/Harbor environment would replace incompatible dependencies; the separate
simulator is required. The legacy vec-noise setup assumes module-valued
`__builtins__`; the pinned build helper invokes it with that namespace and
NumPy already installed. Its Python/C implementation is unmodified. The engine
is installed with `--no-deps` after explicitly installing the frozen runtime
requirements; upstream development-only pylint/pytest packages are unnecessary.

Suite 0.1.2 / files image 0.1.1 bundles the exact 703,175-byte official engine
archive (`65eb34d31f8e22dee04569090c08b346de27f8ef31a398ef675dabba629e1102`).
Installation verifies that archive before extraction and no longer downloads
the engine from GitHub inside the build container. Dependency installation is
separate from engine installation so test and simulator builds share the same
dependency cache. This packaging fix does not change the environment, seed,
observation/action profile, rewards, terminal flags or reference trajectories.

## Validation

Run native tests in their independent dependency image:

```bash
docker build -f game_first_exam/tests/envs/nmmo.Dockerfile -t game-tests:nmmo .
docker run --rm -v "$PWD:/repo:ro" game-tests:nmmo bash game_first_exam/tests/run.sh nmmo
python ci_checks/check-games.py
python game_first_exam/tests/test_game_harbor.py
```

The reference actions are a **partial** upstream Melee baseline, not a success
oracle: both survival references reach 24 ticks and score 0.171875; exploration
references score 0.6875 and 0.5625 before death. They validate reproducible live
execution and nonzero progress, without claiming optimal play or goal reachability
proof. Reference controller randomness uses an independent seed `9000 + seed`
only when generating these frozen actions; it is absent from runtime agent inputs.

Local validation on Windows used independent Python 3.10.21 with the exact
engine versions above (the simulator image pins Python 3.10.19). All **six native
test cases passed**, covering all four frozen trajectories against separate
unwrapped native environments, one reset, read-only methods, invalid-action
nonmutation, native death/horizon mapping, simultaneous independent map caches,
service deduplication, sealed grading, score-tamper rejection and unfinished runs.
Source hashes/OCI digests, task normalization, protocol/resource checks and
standalone Harbor task selection passed. GitHub Actions includes the new native
test image; it has not been run here.

Common layout, service (7 tests), runtime security, configuration, runner and
execution-mode tests passed after using a workspace temporary directory and,
for local HTTP tests, allowing loopback sockets. The complete common run still
has existing Windows path-separator report-metadata failures and two SSL-context
errors in connection tests. `check-games.py` was attempted: suite discovery and
preflight passed at that snapshot, but all-task normalization stopped at Windows
symlink privileges for existing Crafter twins. Other full-suite passes can also
stop on stale image hashes in the pre-existing card worktree; those files were
not rewritten for this integration. The monitor task wiring checks pass, but
its global source-content check is affected by existing checkout byte/hash drift.

Final suite preflight passed for every named suite and the **65-task `all`**
union. All four new tasks also passed the existing shell checks for task fields,
structure, executable scripts and verifier isolation. Existing LLM4CardGame
smoke and match native test files each passed **8 tests** in the original Python
3.12 environment, which still has RLCard 1.2.0 and NumPy 1.26.4.

The initial Windows Harbor **0.23.0** tests stopped at unsupported
`os.utime(..., follow_symlinks=False)`; Docker was unavailable on that host.
The subsequent Linux validation below completes the container/oracle checks.

## Linux validation — 2026-12-03

Suite **0.1.2**, files image **0.1.1**, native engine **2.0.2**, Python **3.10.19**
simulator and native Harbor **0.23.0** passed on Ubuntu 24.04 x86-64 / Docker 29.9.3:

- All **65** frozen tasks passed full suite, digest, image, protocol, resource,
  monitor, task-structure and verifier-isolation checks.
- **57 common**, **17 Harbor integration**, **7 Neural MMO native**, and
  **16 existing card native** tests passed in their independent environments.
- Four fresh Harbor oracle trials completed with separate network-disabled
  native verifiers. All four scores were valid; no environment/infrastructure
  error was reported. The initial state hashes and per-tick native equivalence
  matched the frozen Windows fixtures.
- All four audit MP4s decoded completely. Sealed evidence, image provenance,
  runtime image capture and derived game reports were complete. Resource monitor
  records were present; the optional monitor enforcement flag was **0**.

| Task | Ticks | Native return | `task_score` | Goal achieved |
|---|---:|---:|---:|---:|
| survival i01 | 24 | 22.0 | 0.171875 | 0 |
| survival i02 | 24 | 22.0 | 0.171875 | 0 |
| exploration i01 | 24 | -0.3125 | 0.6875 | 0 |
| exploration i02 | 24 | -0.4375 | 0.5625 | 0 |

The family macro score is **0.3984375**. These are the declared **partial Melee
reference trajectories**; they terminate through native death and do not achieve
the full goals. This verifies the integration and scoring, not a strong policy,
an LLM result, or an official leaderboard score. No model API calls were made in
that oracle validation.

The server could not reach Docker Hub directly; exact original-digest Python,
monitor, Alpine and Harbor-native gost images were imported offline. Harbor's
own Docker provider and egress sidecar were used without replacing the native
verifier or relaxing its network policy. Earlier infrastructure attempts were
retained separately rather than overwritten or merged into the valid score.

The source upload intentionally excluded `.git`. Runner **game-harbor/1.2.1**
now records `git_commit` / `git_dirty` as null and `git_metadata_available=false`
for source exports while retaining source SHA256s. Docker metadata failures still
fail; no synthetic commit is created. No images were published.

## Limited real-model demonstration — 2026-12-03

Two fresh seed-44 episodes were run through native Harbor Codex **0.167.1**,
requesting model **gpt-5.6-terra** from a user-configured third-party Responses
endpoint. Each episode had its own coding-agent session and the same frozen
standard observation/action profile, 128-tick cap and 1200-second agent limit.
The model controlled only player 1; the other 63 players used native Melee.
NPC capacity was 32; the seed-44 world initially spawned 16 NPCs and filled
remaining capacity through the native spawn rules.

| Task | Accepted ticks | Score | Goal | Agent execution |
|---|---:|---:|---|---:|
| survival i01 | 45 | 0.3359375 | Native death; unfinished survival goal | 321.7 s |
| exploration i01 | 16 | 1.0 | Native distance goal reached; agent then finished | 81.7 s |

Both results were independently graded as valid without environment or
infrastructure errors. One goal was achieved. Their mean is **0.66796875** for
this two-episode demonstration only, not the full frozen suite or an official
Neural MMO result. Model aliases and the endpoint do not pin immutable weights.

The original local-terrain recordings were preserved. Additional full-world
2D audit replays reconstructed the accepted real-model actions, matching all
**61** recorded per-tick state fingerprints. Those global views were generated
after the runs and were never model observations; they are not the official
external 3D client. The native recordings and derived MP4s decoded completely.

An earlier launch used a reserved Codex provider ID and exited before any game
action. It is retained separately as a configuration failure. For a custom
Responses endpoint, Codex 0.167.1 requires a distinct provider ID rather than
overriding its reserved built-in `openai` entry. Credentials, personalized
profiles, native run records, controller scripts and media remain outside the
public repository. No task instructions, gameplay rules or score definitions
were changed for the demonstration.
