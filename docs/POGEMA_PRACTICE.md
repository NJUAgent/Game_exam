# POGEMA practice and holdout evaluation

The `pogema` suite contains the 16-role and 32-role practice-and-submit tasks. `pogema-regression` retains the four-role direct Standard smoke test. Both new tasks retain POGEMA's native default observations, actions, collision rule and finish condition. The public instance seed 0 denotes the batch, and its initial-state digest commits to the ten ordered secret instances. Task practice maps use the reproducible index mapping in `exam_pools.py`.

## Restore the original release

The two encrypted files in [configs/pogema/holdouts](../configs/pogema/holdouts) contain the original ordered JSON manifests for suite v2.0.1. The four-role regression needs neither file. Obtain the release passphrase file from the benchmark maintainer through a private channel. A reviewer with an existing copy of the manifests can skip decryption. Running `exam_pools.py` generates different maps and cannot recover this release.

Run these commands from the repository root on a trusted Docker host. Use a private parent directory outside the checkout, visible to the Docker daemon at the same absolute path. Keep the passphrase file outside the mounted directory and all job directories. Only the trusted simulator receives the read-only `/holdouts` mount during the exam. Never publish the key, plaintext, raw verdicts, logs or recordings containing held-out information.

```bash
# Replace these two paths. Use a new directory name for each recheck.
export POGEMA_WORK=/absolute/private/path/to/new-recheck
export RCB_POGEMA_HOLDOUTS="$POGEMA_WORK/holdouts"
mkdir -m 700 "$POGEMA_WORK"
# Requires GnuPG 2.2+. The key file contains one line.
python scripts/pogema_holdouts.py --restore /absolute/private/path/to/holdouts.passphrase
```

For an existing pair, set `RCB_POGEMA_HOLDOUTS` to the directory containing only `16.json` and `32.json`. Run `python scripts/pogema_holdouts.py` to check both files without GnuPG. The check compares the ordered JSON records against both the simulator and verifier instances. Object keys are sorted, whitespace is ignored, and array order matters. A file-level `sha256sum` uses a different encoding.

| File | Records | SHA-256 of canonical JSON |
|---|---:|---|
| `16.json` | 10 | `9b752b7c465a08b4f153ba1c337d16c034067b9b0e443e6433f84eac4bd1cd78` |
| `32.json` | 10 | `d1323644fe17d119fdbf845be2c37a5fe95a02ff537afc4f61820292b468294e` |

## Recheck on Harbor 0.23.0

Keep `POGEMA_WORK` separate from the directory mounted at `/holdouts`. Use the repository's Harbor environment. Verify that Docker can read a staged monitor file before starting any trials. For nested or remote Docker, choose a shared path for both staging and jobs. An incorrect bind mount can present an empty directory to the monitor or prevent Harbor from receiving the verifier's output.

```bash
set -eu
export RCB_LIMITS_ENFORCE=1
python scripts/pogema_holdouts.py
python ci_checks/check-games.py
for suite in pogema pogema-regression; do
  python scripts/prepare_games.py --suite "$suite" --output "$POGEMA_WORK/$suite.json"
  for task in "$POGEMA_WORK/$suite.tasks/"*; do
    limits="$task/environment/rcb_monitor/limits.json"
    image=$(awk '/^FROM / {print $2; exit}' "$task/environment/Dockerfile")
    docker run --rm --network none --mount "type=bind,source=$limits,target=/limits.json,readonly" \
      "$image" cat /limits.json > "$POGEMA_WORK/mount-check.json"
    cmp "$limits" "$POGEMA_WORK/mount-check.json"
  done
  for run in oracle-1 oracle-2 nop; do
    harbor run -c "$POGEMA_WORK/$suite.json" -c "configs/harbor/${run%-*}.json" \
      --plugin game_harbor:GameRecords --jobs-dir "$POGEMA_WORK" \
      --job-name "$suite-$run" -n 1 -y
  done
done
```

Require a complete `game-report/summary.json` for each job. For every trial check `verifier/reward.json` for `result_valid=true`, `infra_error=0`, `resource_enforced=1`, `resource_monitor_missing=0` and no resource violations. Inspect `artifacts/var/rcb-monitor/summary.json` for sealed samples and observed scope. Missing evidence invalidates a monitored run. A no-submission control has no `sealed.py`. Harbor may warn about this optional artifact. Verify that the verdict remains valid and the score is zero.

## Scoring and evidence

Each candidate is checked in a disposable sandbox. The exercise uses independent role interpreters with fresh processes at every reset. Recording covers each formal game from its initial frame. Harbor collects the sealed source, ten episode directories and the batch verdict from the sim. The verifier checks the ordered manifest commitment and recomputes ISR and CSR for every episode from the arrival ledger. Formal execution errors attributable to the policy earn zero for that episode. Infrastructure failures invalidate the attempt. Practice rewards do not contribute. Replay files and per-episode evidence are intended for post-evaluation review and must stay outside the agent image.

Run the native and isolation tests, repository checks, Harbor oracle and no-submission controls before evaluating an agent. The oracle is a partial-credit local search policy. No changes to the common protocol are needed to run the legacy regression suite.

## Validation of the frozen release

The original v2.0.1 tasks were rechecked on Harbor 0.23.0 with enforcement enabled. Both oracle runs produced identical per-role arrival steps on all 20 maps. The two task families have equal weight, so each complete oracle run scored `(0.93125 + 0.796875) / 2 = 0.8640625` macro ISR. The four-role regression is separate. These controls measure the reference policy. Model runs are recorded separately.

| Control | Roles | Games per run | Arrivals | Total steps | Mean ISR | Mean CSR |
|---|---:|---:|---:|---:|---:|---:|
| oracle, each of two runs | 16 | 10 | 149/160 | 499 | 0.931250 | 0.60 |
| oracle, each of two runs | 32 | 10 | 255/320 | 617 | 0.796875 | 0.10 |
| nop | 16 | 10 | 0/160 | 0 | 0 | 0 |
| nop | 32 | 10 | 0/320 | 0 | 0 | 0 |

The separate four-role controls both reached 4/4 in 18 steps, and the no-submission control scored zero. All nine trials had sealed resource records with observed scope, enforcement enabled, no missing-monitor flag and no reported violations. All 63 replays decoded with one initial frame plus one frame per step. Keep trial directories private for any independent recheck.

## Creating a different release

In the pinned simulator environment, run `python exam_pools.py NEW_DIRECTORY` with the runtime modules available. The generator excludes development seeds and checks obstacle layouts and initial states against both practice pools and both holdouts. Keep that directory private. A new pool requires new simulator and verifier commitments, task digests, versioned encrypted files and a separate validation run. Keep the original release material for historical replay.
