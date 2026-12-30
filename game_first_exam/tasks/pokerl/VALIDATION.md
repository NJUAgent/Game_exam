# Integration check

## PR 101, phase two, suite 0.4.1

The reviewed main was `a95d802ad08697cb8d41b5cb886ce3cdf12651e2`.
The original PR head `08c2c3993f9b254f7961d2ad76bf7bea9e2626ff` already
contained it. The clean trial merge tree was `729a9c357c15d287e72bba34f19dca5398d1a2b3`.
The tested fix is `764fa47` (merge tree `15f7a1afc77b9f910120aa9f8166eb9de9c38618`).
The simulator and verifier pin `pokerl-files-0.3.1` at
`sha256:d74635ff1512775b7bd36946a268ec421a4f607a20d192e7322fc44d78360df3`.
The private ROM, three save states and upstream commit are unchanged.
The commands in the historical section also run the current suite when
used at this revision. Select a fresh job name for each run.

### Original inputs and results

Replaying the original actions on the old adapter yielded 2304 for
`00 09` and 1024 for `00 04`. The fixed end-of-battle HP below matches the
native first party slot. All five original returns and completion scores
were unchanged. The final column gives the number of decoded frames at
6 fps, including the initial frame.

| Exam | Seed | Inputs | Old HP | New HP | Native return | Points | Frames |
|---|---:|---:|---:|---:|---:|---:|---:|
| House Exit | 0 | 70 | n/a | n/a | 55.300000 | 100 | 71 |
| Rival Battle | 1 | 810 | 2304 | 9 | 241.800000 | 100 | 811 |
| Story Run | 2 | 2021 | 1024 | 4 | -5732.030228 | 100 | 2022 |
| Starter Sweep (third battle) | 3 | 6544 | 2304 | 9 | -18845.950685 | 100 | 6545 |
| Reach Viridian | 0 | 659 | n/a | n/a | 331.997468 | 100 | 660 |
| Rival Battle loss, repeated A | 1 | 629 | 0 | 0 | 188.900000 | 0 | 630 |

The extra loss is a fixed-input negative control outside the five-task
suite. From the rival save, send `a` at every decision until the episode
ends. The reference win includes four `noop` inputs. The loss ended by
`policy_stop` and a standalone offline verifier accepted the zero score.
The final screen is a white transition. Check the pre-transition battle
frames for the HP display and the fainting or victory message. Use
`game_first_exam/tests/native_pokerl.py` inside the pinned simulator with
the checkout mounted read-only to repeat both the wins and the loss.

### Checks and boundaries

1. Built the main, sim and verifier recipes with `docker build --no-cache`.
   The pinned files-only image was built locally. The suite contains five
   coding tasks. Static checks passed for 49/49 tasks, along with 118
   common and five PokeRL scoring tests. Harbor 0.31.0 passed 57 tests
   each with Typer 0.30.1 and 0.32.0 after handling an omitted config
   path. All 47 standard task selections agreed. No model calls were used.
2. In Docker Desktop on WSL2 the main and sim ran as container root
   without privileged mode or the Docker socket. Each had 1 CPU and
   1024 MiB, with PID caps of 256 and 128 respectively. Only the main
   container's read-only limits and writable agent logs were mounted
   there. The network policy allowed only `sim` during play. The offline
   monitor had 0.5 CPU and 256 MiB. Independent verifier containers had
   no network access. Fresh bridges and the pinned initial states were
   checked across trials. The Oracle receives its own solution by design.
   A separate client on the prepared main image saw no solution, tests,
   simulator files or trusted output directory.
3. The Oracle default and the coding route selected `instruction.md` for
   each task. Each example decoded 46,080 bytes, submitted the example
   `up` action, and rejected `start` without advancing. Observations,
   seven actions, reset boundaries, budgets and scoring match the README.
4. A second upstream wrapper matched the initial state, every observation
   stack, info, incremental reward and native end flags. The first two
   sweep runs reset at steps 2272 and 4293. The exam policy ends the
   final run at 6544. No engine, action timing or observation changes.
5. With the session clock fixed at 599.999, 600 and 600.001 seconds
   the accepted step counts were 1, 0 and 0. Retrying a lost response or
   resubmitting after closure did not advance the game. The last-step
   victory test took precedence over the cap. A simulated engine exception
   produced an invalid environment result with no player score.
6. The isolated verifier accepted the intact rival control and rejected
   eight variants. These changed the score, restored the byte-swapped HP,
   changed a button, substituted the loss trace, removed the trace,
   removed the final record, swapped events or used a nonfinite return.
   This binds the trace to a trusted verdict. It does not authenticate a
   simulator that controls both records.
7. Ran the suite twice. The first job used Typer 0.30.1 with the original
   launcher. The second used Typer 0.32.0 and the patched launcher.
   Harbor regraded each set of five sealed trials without a player.
   All ten pairs of reward and metrics files matched byte for byte within
   their jobs. Across jobs the five trace digests, native metrics and MP4
   hashes matched. All 20 trial and verifier bridges were distinct.
   Compared both sets of 10,109 suite frames and the separate 630 loss
   frames to independent native playback.
   Maximum per-frame RGB mean absolute error was 3.29 on the 0–255 scale
   (limit 12). Each final PNG matched exactly. The frame count follows
   accepted decisions, independent of emulator tick count.
8. The five family means gave 100. Two different sets of three wins tied
   at 60. Splitting one family into a loss and win, with four other wins,
   gave 90. Missing, invalid and rejected submissions kept the official
   macro score empty. Duplicate tasks and nonfinite scores were rejected.
   Seat swaps and head-to-head forfeits do not apply to single-player runs.

### Task quality and coverage follow-up

Rechecked PR head `c7e58df` against the same main. The merge tree was
`21f8c6b69651d53717ed2d823058715802b66ddf`. The five task digests,
instruction hashes, pinned files, 16 runtime source hashes, 43 reporting
bindings and recorded Harbor image inventory matched the retained evidence.
The full Harbor run above covers each task. The additional 17 trials below
used separate Docker containers for the public client, native simulator
and offline verifier. Only the simulator was reachable on each private
game network. These trials did not invoke a model or rerun Harbor.

Each cell gives accepted actions / exam points. Each policy started from
the same task save, seed setting and initial fingerprint. Replay the same
button until `done` or use the frozen `solution/actions.json` in order.

| Task | Step limit | Seconds | Only noop | Only A | Reference |
|---|---:|---:|---:|---:|---:|
| House Exit | 200 | 600 | 200 / 0 | 200 / 0 | 70 / 100 |
| Rival Battle | 1000 | 600 | 1000 / 0 | 629 / 0 | 810 / 100 |
| Story Run | 3000 | 600 | 3000 / 0 | 3000 / 0 | 2021 / 100 |
| Starter Sweep | 9000 | 1800 | 9000 / 0 | 9000 / 0 | 6544 / 100 |
| Reach Viridian | 1500 | 600 | 1500 / 0 | 1500 / 0 | 659 / 100 |

- For House Exit, prepend 130 no-ops to the 70 reference actions. The
  goal was reached on action 200 and earned 100, with native return 55.8.
- For Starter Sweep, repeat the first 2272 reference inputs three times.
  The player won all three battles with Bulbasaur. The species mask was
  1 and the score was 0, as required by the distinct-starter objective.
- Rival Battle's idle step-limit result (return -50) and the loss from pressing A
  (return 188.9) both score zero. The objective is victory. Intermediate
  progress and reward shaping are intentionally excluded from ranking.
- All five reference runs reproduced the prior Harbor trace and MP4 hashes.
  The 17 new recordings decoded at 6 fps with 46,166 frames for 46,149
  accepted actions. An offline verifier accepted every unmodified result.
- Tested the clock at the configured limit and 1 ms on either side on
  all five tasks, together with duplicate, late and failed requests.
  For each verifier, one intact control passed and six mutations failed
  (wrong score, changed button, replaced trace, missing trace, missing
  verdict and nonfinite return). All changes were made to test copies.
- All tasks are single-player, action-stepped coding tasks. Sweep adds two
  automatic resets and a longer clock. There are no seats, opponents,
  league fixtures, draws or competitive forfeits. Synthetic mode and
  observation-profile changes produced separate groups of one and four.

## Historical restricted Oracle verification on WSL2

Branch suite 0.4.0. The selected 5 exams used native Harbor 0.31.0 with Docker Desktop and a separate network-disabled verifier. Resource enforcement was enabled. The Oracle used the public coding interface with no model host. Only the internal `sim` service was allowed during execution. Setup and grading had no egress.

Run from a clean checkout after preparing the dependencies described in the README. Use a new job name for each run.

```bash
python ci_checks/check-games.py
RCB_LIMITS_ENFORCE=1 harbor run --game-suite pokerl --standard --game-network restricted -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name pokerl-local -y
```

The explicit network flag takes precedence over shell and project defaults. The restricted launcher prepares the task before starting Harbor. To grade the same sealed evidence in a separate job, keep the prepared task directories, Docker images and source job until verification finishes. The following command does not start another player.

```bash
export RCB_LIMITS_ENFORCE=1
python - <<'PY'
import json
from pathlib import Path

job = Path("jobs/pokerl-local").resolve()
config = json.loads((job / "config.json").read_text())
regrade = {
    "schema_version": 2,
    "source_jobs": [{"type": "local", "action": "regrade", "path": str(job)}],
    "tasks": config["tasks"],
    "environment": config["environment"],
    "retry": {"max_retries": 0},
}
(job.parent / "pokerl-regrade.json").write_text(json.dumps(regrade))
PY
harbor run -c jobs/pokerl-regrade.json --plugin game_network:AgentNetwork --jobs-dir jobs --job-name pokerl-regrade -y
```

Static checks passed for all 49 tasks in this branch. Common tests and the Harbor integration tests passed. Independent regrading used a second Harbor job with `source_jobs` set to `regrade` and the frozen task and environment configuration. We matched source trial IDs and compared reward and metrics files byte for byte. Each row below has a valid grade, a sealed monitor record without reported violations and a video with one initial frame plus one per accepted step. Scores are single reference runs. They do not estimate model performance.

| Exam | Seed | Steps | MP4 frames | Native return | Primary | End | Monitor samples |
|---|---:|---:|---:|---:|---:|---|---:|
| `pokerl-house-exit-i01-standard` | 0 | 70 | 71 | 55.3 | 100 | native_terminated | 3 |
| `pokerl-reach-viridian-i01-standard` | 0 | 659 | 660 | 331.997 | 100 | policy_stop | 3 |
| `pokerl-rival-battle-i02-standard` | 1 | 810 | 811 | 241.8 | 100 | policy_stop | 4 |
| `pokerl-starter-sweep-i04-standard` | 3 | 6544 | 6545 | -18846 | 100 | policy_stop | 10 |
| `pokerl-story-run-i03-standard` | 2 | 2021 | 2022 | -5732.03 | 100 | policy_stop | 5 |

The run uses the locally prepared ROM image. This release restores stock input timing and all observation channels. The rival task now allows 1000 native decisions because the winning native control took 810. Do not aggregate scores from previous timing profiles.
