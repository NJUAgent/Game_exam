# LSY Drone Racing

[Level 2 instructions](lsy-drone-racing-level2-i01-standard/instruction.md) · [Suite 1.1.1](../../../configs/game_suites/lsy-drone-racing.toml) · [Source and license](../../benchmarks/lsy_drone_racing/) · [Upstream](https://github.com/learnsyslab/lsy_drone_racing/tree/13b69b176f52bf1c92f2830c6d4c133fe69c2797)

## Exam and interface

The single standard Exam accepts **coding**. The entrant writes a Python controller during 1,800 wall-clock seconds of restartable Level 0 practice. The sealed program then flies 20 hidden Level 2 races. Direct text and vision agents cannot submit a program through a turn interface. The task provides neither pixels nor an interactive desktop for CUA or a viewer. Replay is produced after evaluation.

- `GameClient` exposes the nominal track, editable practice layouts and perturbations, reset and step. A separate service runs one operation at a time. For a long reset or step, HTTP 202 gives the client a read-only result path. Only the original POST can advance the simulation. The controller sees the native twelve observation fields, including nominal object poses until horizontal detection, plus empty `info`. A `compute_control` call returns 16 state targets. JSON is only the adapter transport. Each accepted action advances 10 physics ticks at 500 Hz, with a 50 Hz control clock. Reading state does not advance the simulation.
- The [registered contract](../../benchmarks/lsy_drone_racing/contract.py) uses the shared instance validator, interface description, submission cutoff, simulator sealing hook and files-image checks. A live single-episode client cannot represent resettable course editing followed by a frozen directory evaluated on a private panel. LSY keeps those operations and the confined controller worker in its own module. Harbor and GameRecords own selection, launch, time limits, collection, isolation checks and reporting.
- The source grants only the local `sim` service. Restricted staging applies the shared isolated bridge and drops `NET_RAW` on main. Only the installed model harness may use one approved model endpoint, with no search or retrieval. Oracle and Nop use no external host. The separate verifier is offline. Enable resource enforcement for measured runs and inspect `verifier/resource_limits.json`. The monitor alone observes host processes under the shared monitor contract.
- The verifier freezes regular files from `/app/output/submission/`, then runs a fresh unprivileged worker per race with a read-only chroot, syscall allowlist, resource limits and bounded messages. Only the trusted verifier owns the Level 2 simulator and derives the panel. A controller error fails that race. Missing or invalid panel material, sandbox startup failure or a mismatched instance invalidates the run.

## Native behavior and scoring

The MIT [simulator](https://github.com/learnsyslab/lsy_drone_racing/blob/13b69b176f52bf1c92f2830c6d4c133fe69c2797/scripts/sim.py) is packaged for Linux amd64 with Crazyflow 0.4.0, Gymnasium 1.4.0 and JAX 0.11.0. Only the single-player `DroneRacing-v0` is registered. The upstream simulation modules, collision assets, controller base and both levels' `sim` and `env` settings are retained. [SOURCE.json](../../benchmarks/lsy_drone_racing/SOURCE.json) records the revision and configuration hashes.

The adapter disables the GUI, pins CPU execution and explicitly seeds each reset for a shared panel. Upstream's demo can instead advance an RNG stream across resets. Practice permits track edits. Evaluation exposes the nominal public configuration subset and enforces program limits. No hardware, ROS, multi-drone environment or extra action mode is exposed. The original flight dynamics, observation masking, directed gate checks, collisions, reward and Gymnasium 1,500-action cap apply. The last observation must show five crossings and callbacks must complete normally. Each step at full progress yields −1, otherwise 0. This diagnostic return is independent of ranking.

- GameRecords reports finishes / 20 in [0, 1]. The only task and family carry the same score. There is no additional point conversion. Binary success denotes qualification under the [upstream 50% rule](https://github.com/learnsyslab/lsy_drone_racing/blob/13b69b176f52bf1c92f2830c6d4c133fe69c2797/docs/challenge/online_competition.md).
- Rank only entries with at least 10 finishes by ascending mean finish time. A finish after N actions contributes N − 1 ticks. Compare exact fractions `total_ticks / (50 * finishes)`, display completion rate alongside time and give equal means equal ranks. Failed races have no time. Zero finishes give a null mean. Missing submissions produce 20 `no_entry` rows. Invalid infrastructure evidence is excluded.
- Compare one valid trial per entry from the same source Exam, delivered instruction, instance and panel. Never pool different versions or practice runs. The [leaderboard](../../../scripts/lsy_leaderboard.py) checks the archived submission and reconciles the trusted race rows, action log, Harbor rewards, final state and GameRecords report.
- Keep each job directory's original Harbor name. Each job UUID and trial UUID may appear only once. The leaderboard rejects mismatched identities, incomplete audits and missing or inconsistent monitor records, even when a saved report still contains a score. Independent trials with the same submission and exact mean time can tie.

## Reproduce with Harbor 0.31.0

Use the editable checkout, Docker Compose and a containerd image store. Prepare pinned build dependencies before offline execution. Generate a fresh 32-byte key for a smoke panel. Use the same private key for all entrants and retries on a competition panel. Store it outside jobs and source control. Keep the staged task alongside job records.

```bash
python ci_checks/check-games.py
python scripts/prepare_games.py --suite lsy-drone-racing --validate-only
harbor run --game-suite lsy-drone-racing --standard --for-agent-type coding --list
harbor run --game-suite lsy-drone-racing --standard --for-agent-type coding \
  -c configs/harbor/codex-deepseek.json --show-instruction

umask 077
work=$(mktemp -d)
openssl rand -hex 32 > "$work/panel.key"
export LSY_PANEL_KEY="$(cat "$work/panel.key")" RCB_LIMITS_ENFORCE=1 GAME_NETWORK=restricted
python scripts/prepare_games.py --suite lsy-drone-racing --output "$work/lsy.json"
for agent in oracle nop; do
  harbor run -c "$work/lsy.json" -c "configs/harbor/$agent.json" \
    --jobs-dir "$work/jobs" --job-name "lsy-$agent" --plugin game_harbor:GameRecords -y
done
python scripts/lsy_leaderboard.py "$work/jobs/lsy-oracle" "$work/jobs/lsy-nop"
```

The first two Harbor commands only inspect selection and instructions. For actual coding runs use the [native agent profiles](../../../configs/harbor/README.md) with the suite selector. Never place provider or panel credentials in the submission. Keep practice statistics in `artifacts/data/practice.json` apart from the official `verifier/final.json`. Retain Harbor's lock, results, monitor records and GameRecords report. In the verifier directory, `event.json` binds the submission and panel hashes to 20 results. `episode.jsonl` contains resets and accepted actions with post-step observations and rewards. `replay.mp4` is a 10 fps top view from those observations, sampled every five steps with a final status hold per race. `recording.json` maps frames to race steps. Rendering has no effect on the verdict.

## Regression

```bash
python game_first_exam/tests/test_game_harbor.py
docker build -f game_first_exam/tests/envs/lsy_drone_racing.Dockerfile -t game-tests:lsy_drone_racing .
docker run --rm --network none -v "$PWD:/repo:ro" game-tests:lsy_drone_racing bash game_first_exam/tests/run.sh lsy_drone_racing
```

Also run the [common tests](../../../docs/VALIDATION.md). Keep job outputs, local test panels, logs and images outside Git.
