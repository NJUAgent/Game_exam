# Integration check

## Provenance update for suite 0.5.5

The files image changes only SOURCE.json to document recovered checkpoint
paths and conditional team selection. Simulator and verifier Dockerfiles
copy the same runtime files. The files image reference and all 18 task
digests changed. The full Harbor runs below used 0.5.4. The new metadata
is covered by the [checkpoint tests](../../tests/test_vgc_scoring.py).

## Checkpoint audit for suite 0.5.4

The four local opponent archives are byte-identical to their introduction in
7be63f9. The archive settings and model index comparison are recorded in
[SOURCE.json](../../benchmarks/vgc/SOURCE.json). Run the source tests in
[the scoring suite](../../tests/test_vgc_scoring.py) to verify the local
artifacts without deserializing model objects. Original training seeds and
data selection remain unverified.

This revision corrects the eight affected task descriptions and repins the
files image for all 18 tasks. No policy weights, actions, game rules or
scoring code changed. Historical runs for older digests are listed separately below.

The tracked executable mode of verify_episode.py is restored to match the
existing episode-files 1.0.0 OCI digest. Local checks cover the files image
contents, all suite bindings, common tests, Harbor 0.31.0 integration tests
and the 18-task synthetic ranking fixture.

### Isolated Harbor runs on suite 0.5.4

Tested commit `7aaee7909afa435a3c690c8df71e1cb60a467d9a` on WSL2 with
Harbor 0.31.0, Oracle, seed 0 and resource enforcement. The local build
of `vgc-files-0.5.2` matched the [pinned manifest](../../images/vgc-files/FILES.json).
Run the following selection in three batches with the flags listed below.
The two LLM opponents require the host bridge credential. Never pass it
to the agent, opponent or simulator containers.

```sh
export RCB_LIMITS_ENFORCE=1
run_vgc() {
  harbor run --game-suite vgc --standard --game-network restricted \
    -c configs/harbor/oracle.json --plugin game_harbor:GameRecords "$@" -y
}
run_vgc -n 2 -i '*-vs-random-*' -i '*-vs-maxbasepower-*' -i '*-vs-simpleheuristics-*'
run_vgc -n 1 -i '*-vs-llm-*'
run_vgc -n 2 -i '*-vs-bc*' -i '*-vs-sp*'
```

A separate network-disabled seed-zero vs-random regression on this
build rejected five duplicate switches in 16 native decisions. The
preview, player view and strict joint-order tests passed.

All 18 trials ran to completion. Agents could reach only sim. Separate
network-disabled verifiers graded each trial. A second Harbor regrade
without agent execution reproduced reward.json and metrics.json byte
for byte. The host bridge handled 16 fixed and 14 held-out DeepSeek
requests with no reported failures. No invalid action was recorded.

Showdown replays agreed with the outcomes of all 50 battles. Each live
6 fps video decoded to one initial frame plus one per submission. Frame
headers were checked against the draft and joint decision counts and
the last result against the final battle. Two submissions form one
decision. The next battle starts automatically in a series. The original
evidence passed and each verifier rejected a changed score, changed
action, swapped trajectory and removal of the final state, trace or seal.

| Task | Wins | Submissions | Frames | Score | Success |
|---|---:|---:|---:|---:|---|
| vgc-vs-bc-heldout-i01-standard | 0/1 | 26 | 27 | 0 | no |
| vgc-vs-bc-i01-standard | 1/1 | 26 | 27 | 1 | yes |
| vgc-vs-bcsp-heldout-i01-standard | 0/5 | 134 | 135 | 0 | no |
| vgc-vs-bcsp-i01-standard | 5/5 | 106 | 107 | 1 | yes |
| vgc-vs-bcsp16-heldout-i01-standard | 1/5 | 108 | 109 | 0.2 | no |
| vgc-vs-bcsp16-i01-standard | 4/5 | 102 | 103 | 0.8 | yes |
| vgc-vs-llm-heldout-i01-standard | 0/1 | 20 | 21 | 0 | no |
| vgc-vs-llm-i01-standard | 1/1 | 22 | 23 | 1 | yes |
| vgc-vs-maxbasepower-heldout-i01-standard | 0/1 | 20 | 21 | 0 | no |
| vgc-vs-maxbasepower-i01-standard | 1/1 | 22 | 23 | 1 | yes |
| vgc-vs-random-heldout-i01-standard | 1/1 | 18 | 19 | 1 | yes |
| vgc-vs-random-i01-standard | 1/1 | 22 | 23 | 1 | yes |
| vgc-vs-simpleheuristics-heldout-i01-standard | 0/1 | 20 | 21 | 0 | no |
| vgc-vs-simpleheuristics-i01-standard | 0/1 | 46 | 47 | 0 | no |
| vgc-vs-sp-heldout-i01-standard | 2/5 | 136 | 137 | 0.4 | no |
| vgc-vs-sp-i01-standard | 4/5 | 108 | 109 | 0.8 | yes |
| vgc-vs-sp16-heldout-i01-standard | 2/5 | 108 | 109 | 0.4 | no |
| vgc-vs-sp16-i01-standard | 5/5 | 116 | 117 | 1 | yes |

Oracle passed 9 of the 18 tasks. The primary score is the fraction of battles won. Native incremental
return was zero throughout. These are single stochastic runs. Keep
fixed and held-out results separate and distinguish single battles from
five-battle series. This sample does not meet the repeated ranking schedule.

## Stage 2 for suite 0.5.3

The base was main `a95d802ad086` and PR #2 at `e4404439c510` before these changes. The base was an ancestor of the PR. Results below use the updated frozen tasks and the episode-files 1.0.0 verifier binding.

Harbor 0.31.0 on WSL2 ran the coding route with Oracle, restricted networking and enforced resource monitoring. 16 of 18 tasks produced valid results. A separate offline Harbor regrade reproduced the reward and metric files byte for byte. Each valid trial rejected six independent changes to the collected evidence (score, action, swapped trace and each of the three required files removed in turn). Video decoding at 6 fps included the initial image plus one frame per step. The final frame was compared to the recorder PNG.

| Task | Seed | Steps | Frames | Native return | Primary | Goal |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| vgc-vs-bc-heldout-i01-standard | 0 | 18 | 19 | 0 | 0.0 | no |
| vgc-vs-bc-i01-standard | 0 | 22 | 23 | 0 | 1.0 | yes |
| vgc-vs-random-heldout-i01-standard | 0 | 18 | 19 | 0 | 1.0 | yes |
| vgc-vs-random-i01-standard | 0 | 20 | 21 | 0 | 1.0 | yes |
| vgc-vs-maxbasepower-heldout-i01-standard | 0 | 16 | 17 | 0 | 0.0 | no |
| vgc-vs-maxbasepower-i01-standard | 0 | 22 | 23 | 0 | 1.0 | yes |
| vgc-vs-simpleheuristics-heldout-i01-standard | 0 | 20 | 21 | 0 | 1.0 | yes |
| vgc-vs-simpleheuristics-i01-standard | 0 | 22 | 23 | 0 | 1.0 | yes |
| vgc-vs-bcsp-heldout-i01-standard | 0 | 110 | 111 | 0 | 0.0 | no |
| vgc-vs-bcsp-i01-standard | 0 | 116 | 117 | 0 | 1.0 | yes |
| vgc-vs-sp-heldout-i01-standard | 0 | 106 | 107 | 0 | 0.0 | no |
| vgc-vs-sp-i01-standard | 0 | 108 | 109 | 0 | 1.0 | yes |
| vgc-vs-bcsp16-heldout-i01-standard | 0 | 118 | 119 | 0 | 0.0 | no |
| vgc-vs-bcsp16-i01-standard | 0 | 110 | 111 | 0 | 0.6 | yes |
| vgc-vs-sp16-heldout-i01-standard | 0 | 146 | 147 | 0 | 0.4 | no |
| vgc-vs-sp16-i01-standard | 0 | 108 | 109 | 0 | 1.0 | yes |
| vgc-vs-llm-heldout-i01-standard | 0 | - | - | - | - | pending |
| vgc-vs-llm-i01-standard | 0 | - | - | - | - | pending |

The seed-zero vs-random regression blocked 13 conflicting switch pairs during the first 15 decisions. The native match finished in 21 decisions without a fallback warning. Both remote trials remain pending following a provider quota failure in PTCG. A simulated draft does not establish remote availability. For the 48 completed battles, fixed and held-out single games yielded 4/4 and 2/4 wins. Five-game tasks yielded 18/20 and 2/20 wins respectively. A uniform legal controller with RNG seed 0 scored 1, 0, 0.2 and 0.2 on random, random-heldout, sp and sp-heldout, against 1, 1, 1 and 0 for Oracle. These are unpaired stochastic samples. The repeated leaderboard rejected the incomplete number of repetitions.

The project check, common tests, Harbor integration tests and frozen-list ranking fixtures passed. The timing and fault fixtures exercise the shared service with a controlled clock. The Docker runs used normal deadlines. This review did not test a live model agent. The trusted simulator seal detects changes after collection under the host trust assumption.

```sh
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
PYTHONPATH=scripts:. python game_first_exam/tests/test_game_harbor.py
python game_first_exam/tests/check_suite_results.py vgc
```

## Earlier evidence

The remaining sections concern earlier suite versions. They do not certify the current verifier.

## Suite 0.5.2 on native Harbor 0.31.0 in WSL2

Oracle used the public coding interface on revision `cbac41a`. Each trial ran
with `--game-network restricted` and `RCB_LIMITS_ENFORCE=1`. During play
the agent could reach only `sim`. The two remote matches used a trusted host
service for 33 DeepSeek requests in total. Neither the agent nor the simulator
received the API key or direct Internet access. The launcher enforced a
no-network baseline before and after play and a separate offline verifier. The isolation records identify the
`harbor-0.31.0-wsl2-loopback` policy. Each monitor was sealed without violations.

All 18 trials produced valid scores. A second Harbor job per batch used
`regrade` on sealed artifacts without an agent. Each pair of `reward.json` and
`metrics.json` files matched byte for byte. This checks grading from sealed
evidence without re-running the game. Every action sequence had contiguous steps,
unique request IDs, zero invalid actions and the reported reward sum. All MP4s
decoded at 6 fps with one initial frame plus one per submission. The decoded last
frame was compared with `replay.last.png` after lossy compression.

The last four columns show the native wins, scheduled games, win fraction
and number of opponent requests. The first four submissions of each game
matched the recorded team order. Showdown replay outcomes agreed with all
per-game results. Both teams had six distinct
species in each replay. We checked the fixed rosters and the first two player
leads against the selected order. The Oracle won 29 of 50 games and succeeded
on 11 of 18 exams (one win for a single game or at least three of five).
These single episodes do not estimate model strength.

| Exam | Steps | Frames | Wins | Games | Primary | Host calls |
|---|---:|---:|---:|---:|---:|---:|
| `vgc-vs-bc-heldout-i01-standard` | 20 | 21 | 1 | 1 | 1.0 | 0 |
| `vgc-vs-bc-i01-standard` | 26 | 27 | 1 | 1 | 1.0 | 0 |
| `vgc-vs-bcsp-heldout-i01-standard` | 164 | 165 | 1 | 5 | 0.2 | 0 |
| `vgc-vs-bcsp-i01-standard` | 104 | 105 | 4 | 5 | 0.8 | 0 |
| `vgc-vs-bcsp16-heldout-i01-standard` | 114 | 115 | 1 | 5 | 0.2 | 0 |
| `vgc-vs-bcsp16-i01-standard` | 112 | 113 | 3 | 5 | 0.6 | 0 |
| `vgc-vs-llm-heldout-i01-standard` | 18 | 19 | 0 | 1 | 0.0 | 14 |
| `vgc-vs-llm-i01-standard` | 26 | 27 | 1 | 1 | 1.0 | 19 |
| `vgc-vs-maxbasepower-heldout-i01-standard` | 20 | 21 | 0 | 1 | 0.0 | 0 |
| `vgc-vs-maxbasepower-i01-standard` | 22 | 23 | 0 | 1 | 0.0 | 0 |
| `vgc-vs-random-heldout-i01-standard` | 22 | 23 | 1 | 1 | 1.0 | 0 |
| `vgc-vs-random-i01-standard` | 24 | 25 | 1 | 1 | 1.0 | 0 |
| `vgc-vs-simpleheuristics-heldout-i01-standard` | 20 | 21 | 0 | 1 | 0.0 | 0 |
| `vgc-vs-simpleheuristics-i01-standard` | 20 | 21 | 0 | 1 | 0.0 | 0 |
| `vgc-vs-sp-heldout-i01-standard` | 170 | 171 | 3 | 5 | 0.6 | 0 |
| `vgc-vs-sp-i01-standard` | 112 | 113 | 4 | 5 | 0.8 | 0 |
| `vgc-vs-sp16-heldout-i01-standard` | 104 | 105 | 3 | 5 | 0.6 | 0 |
| `vgc-vs-sp16-i01-standard` | 110 | 111 | 5 | 5 | 1.0 | 0 |

### Fixes verified by this run

The first 0.5.0 batch exposed two problems. Species aliases expanded the
fixed team to eight entries, and both players could receive the first roster.
Version 0.5.1 passes the packed teams through unchanged and assigns the second
player its own team. Its first-legal-action Oracle lost all 50 games and
sometimes targeted its own partner. Version 0.5.2 changes the reference policy
to prefer opposing targets using only visible information. It leaves the
action space, opponents and scoring unchanged. We reran all 18 tasks for the
table above and excluded earlier attempts.

The WSL2 snapshot passed 62 task checks, 126 common tests (including eight
VGC tests), 57 Harbor tests and six opponent tests. The lost-reply fixture
includes the public active slots used by the updated Oracle.

## Suite 0.5.0 local checks

Suite 0.5.0 changed team selection, the player view and verifier evidence.
These local checks preceded the Harbor trials above. Older Harbor results
below apply only to the versions shown.
The rematch statistics test uses synthetic reports and cannot establish a win rate.

The WSL2 Git snapshot passed 62/62 frozen task checks and 125/125 common tests,
including seven VGC tests. Restricted staging succeeded for all 18 VGC tasks.
Each staged agent had a restricted network policy, an offline verifier, a
matching task digest and an updated external-material paragraph. These are
configuration checks only. The generated files image digest matched the
pinned reference without loading or publishing an image.

- Run `python ci_checks/check-games.py` and `bash game_first_exam/tests/run.sh common`
  in a Linux checkout. The latter includes `test_vgc_scoring.py` for the 18
  instance pairs, scheduled denominators, draft validation, strict switches,
  per-battle evidence, source hashes and repeated evaluation.
- Run `python game_first_exam/tests/native_vgc_preview.py` with the pinned
  poke-env fork. This network-free check parses six-member native requests.
  The four legal lists had lengths 6, 5, 4 and 3. Picks 6, 2, 4 and 1 produced
  `/team 6241` through the native asynchronous draft builder. A stub returning
  the first option four times produced two opponent pairs [1, 2] and [3, 4]
  through SingleAgentWrapper. A forced double replacement rejected a duplicate
  reserve without submitting the pair. The check also covers player-only PP
  and stats, boosts, effects, field starts and side conditions.
- The policy encoder matched the upstream file by SHA-256. Comparing the pure
  NumPy embedding functions from both files on the same native preview fixture
  at zero, two and four selections yielded identical 6,936-element arrays
  in all three cases. The last fixture also set Trick Room and an attack boost.
  All five checkpoint archives declare preview support and the same input sizes.
  The optional second-stream mirror comparison is separate from Oracle grading.

## Historical restricted Oracle verification on WSL2

Branch suite 0.4.1. The selected 16 exams used native Harbor 0.31.0 with Docker Desktop and a separate network-disabled verifier. Resource enforcement was enabled. The Oracle used the public coding interface with no model host. Only the internal `sim` service was allowed during execution. Setup and grading had no egress.

Run from a clean checkout after preparing the dependencies described in the README. Use a new job name for each run.

```bash
python ci_checks/check-games.py
RCB_LIMITS_ENFORCE=1 harbor run --game-suite vgc --standard --game-network restricted -x '*vs-llm*' -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir jobs --job-name vgc-local -y
```

The explicit network flag takes precedence over shell and project defaults. The restricted launcher prepares the task before starting Harbor. To grade the same sealed evidence in a separate job, keep the prepared task directories, Docker images and source job until verification finishes. The following command does not start another player.

```bash
export RCB_LIMITS_ENFORCE=1
python - <<'PY'
import json
from pathlib import Path

job = Path("jobs/vgc-local").resolve()
config = json.loads((job / "config.json").read_text())
regrade = {
    "schema_version": 2,
    "source_jobs": [{"type": "local", "action": "regrade", "path": str(job)}],
    "tasks": config["tasks"],
    "environment": config["environment"],
    "retry": {"max_retries": 0},
}
(job.parent / "vgc-regrade.json").write_text(json.dumps(regrade))
PY
harbor run -c jobs/vgc-regrade.json --plugin game_network:AgentNetwork --jobs-dir jobs --job-name vgc-regrade -y
```

Static checks passed for all 62 tasks in this branch. Common tests and the Harbor integration tests passed. Independent regrading used a second Harbor job with `source_jobs` set to `regrade` and the frozen task and environment configuration. We matched source trial IDs and compared reward and metrics files byte for byte. Each row below has a valid grade, a sealed monitor record without reported violations and a video with one initial frame plus one per accepted step. Scores are single reference runs. They do not estimate model performance.

| Exam | Seed | Steps | MP4 frames | Native return | Primary | End | Monitor samples |
|---|---:|---:|---:|---:|---:|---|---:|
| `vgc-vs-bc-heldout-i01-standard` | 0 | 22 | 23 | 0 | 0 | native_terminated | 10 |
| `vgc-vs-bc-i01-standard` | 0 | 12 | 13 | 0 | 0 | native_terminated | 9 |
| `vgc-vs-bcsp-heldout-i01-standard` | 0 | 118 | 119 | 0 | 0 | native_terminated | 18 |
| `vgc-vs-bcsp-i01-standard` | 0 | 68 | 69 | 0 | 0 | native_terminated | 10 |
| `vgc-vs-bcsp16-heldout-i01-standard` | 0 | 74 | 75 | 0 | 0 | native_terminated | 11 |
| `vgc-vs-bcsp16-i01-standard` | 0 | 98 | 99 | 0 | 0 | native_terminated | 11 |
| `vgc-vs-maxbasepower-heldout-i01-standard` | 0 | 16 | 17 | 0 | 0 | native_terminated | 7 |
| `vgc-vs-maxbasepower-i01-standard` | 0 | 8 | 9 | 0 | 0 | native_terminated | 5 |
| `vgc-vs-random-heldout-i01-standard` | 0 | 20 | 21 | 0 | 0 | native_terminated | 3 |
| `vgc-vs-random-i01-standard` | 0 | 10 | 11 | 0 | 0 | native_terminated | 9 |
| `vgc-vs-simpleheuristics-heldout-i01-standard` | 0 | 14 | 15 | 0 | 0 | native_terminated | 13 |
| `vgc-vs-simpleheuristics-i01-standard` | 0 | 18 | 19 | 0 | 0 | native_terminated | 7 |
| `vgc-vs-sp-heldout-i01-standard` | 0 | 84 | 85 | 0 | 0 | native_terminated | 10 |
| `vgc-vs-sp-i01-standard` | 0 | 66 | 67 | 0 | 0 | native_terminated | 15 |
| `vgc-vs-sp16-heldout-i01-standard` | 0 | 84 | 85 | 0 | 0.2 | native_terminated | 17 |
| `vgc-vs-sp16-i01-standard` | 0 | 80 | 81 | 0 | 0 | native_terminated | 16 |

The initial batch recorded interrupted connections for BCSP16, Random held-out and SP held-out. Docker also stopped during SP16. The four incomplete attempts are excluded. Their replacement trials use the same request ID, step and command when a response disconnects. The twelve uninterrupted results used the previous Oracle with identical move selection. The solver changed, the engine and grading did not. The seed-zero Random run complements the negative switch tests below. We checked the native replay winner against the sealed outcome of each battle, including all five battles in each series.

## Native Harbor 0.31.0 on WSL2

This is the VGC subset of one seven-task Oracle job across the PTCG and VGC branches. The test used Docker Desktop on kernel `6.6.87.2-microsoft-standard-WSL2` with resource enforcement enabled. API counts include warm-ups. One sample per exam verifies execution and scoring only.

| Exam | Seed | API calls | Steps | MP4 frames | Native return | Win | Monitor samples |
|---|---:|---:|---:|---:|---:|---:|---:|
| vgc-vs-llm-heldout-i01-standard | 0 | 9 | 14 | 15 | 0.0 | 0.0 | 4 |
| vgc-vs-llm-i01-standard | 0 | 10 | 16 | 17 | 0.0 | 0.0 | 5 |

Both native Showdown replay winners agreed with the trusted battle outcomes. Each pair of accepted submissions represents one joint decision.

All seven trials ended at native termination without a Harbor exception, rejected action, resource violation or retry of a trial. Every distinct accepted step had one request ID. Reward sums agreed with final returns. The video decoded to one initial frame and one frame per step. Harbor recorded separate verifiers, valid live grades and a complete GameRecords report.

A second Harbor job used `source_jobs` with action `regrade`, the same staged tasks and no opponent credential. It restored evidence without executing an agent. All seven pairs of `reward.json` and `metrics.json` files matched byte for byte. See [regrade instructions](../../../docs/VALIDATION.md).

The agent policy went from no network to only `sim` and back to no network. The verifier remained on no network throughout. The two internal agent bridges and one verifier bridge were distinct in each trial, with 21 unique bridge IDs. No agent model route was granted. The host alone handled DeepSeek opponent calls.

The first diagnostic batch was discarded after an interrupted ReAct reply and a failing post-revocation test. The reported run used stable request IDs and kernel-level denial on revocation. The closed-bridge regression tested an authorized service and an unapproved peer across both transitions. The two branches independently passed `check-games.py`, 57 Harbor tests, nine offline tests, six opponent tests and five WSL tests including the Docker check.

To run the combined selection in a checkout containing both suites, set `GAME_OPPONENT_DEEPSEEK_KEY` on the trusted host and run the following command. This incurs API charges. For one branch use the corresponding suite and family commands below.

```bash
RCB_LIMITS_ENFORCE=1 harbor run --game-suite all --standard -i 'ptcg-vs-llm*' -i 'vgc-vs-llm*' -n 5 \
  -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```

## Suite 0.3.0 verification

The restricted Compose trial used the Python client against `vs-random`, seed 0. It attempted a duplicate switch 11 times. Each attempt returned `invalid_action`, preserved the observation and step, and allowed a legal follow-up. The final record contained 34 accepted submissions, 17 joint decisions and a native loss. The grade was valid with primary win fraction 0 and return 0. The MP4 decoded to 35 frames. The Showdown replay winner agreed with the recorded loss. No joint-order warning appeared.

Showdown listened on loopback. The main container could not reach port 7200. Under load the TCP listener sometimes preceded WebSocket readiness, so all opponent connections now allow 60 seconds for opening the local socket. The monitor started 16.09 seconds after the simulator container in the repeat trial. The PID budget is 256 to accommodate both the server and encoder.

Two additional [native duplicate-switch checks](../../tests/native_vgc.py) exercised 18 and 9 joint decisions, rejecting 12 and 7 duplicates. The [native mirror](../../tests/native_vgc_mirror.cjs) also ran during the 48 battles below. All 50 matches agreed from initialization through terminal events, including the actual Showdown seed and orders. Independent runs can differ because the Python seed alone does not seed the Showdown PRNG.

The 0.3.0 run excluded the two remote opponents. This historical sample cannot establish a complete 18-family ranking.

## Native series checks

The fixed-input smoke test chose the first listed move or the first legal action when a move was unavailable. It ran the adapter in a network-disabled policy container with the same pinned assets, checked the configuration fingerprint, then called the metric validator at series end. These 48 battles check execution and scoring. They are not independent Harbor trials or model scores.

| Family | Submissions | Battles | Wins | Primary |
|---|---:|---:|---:|---:|
| `vs-bc-heldout` | 16 | 1 | 0 | 0.0 |
| `vs-bc` | 18 | 1 | 0 | 0.0 |
| `vs-bcsp-heldout` | 82 | 5 | 0 | 0.0 |
| `vs-bcsp` | 98 | 5 | 0 | 0.0 |
| `vs-bcsp16-heldout` | 94 | 5 | 0 | 0.0 |
| `vs-bcsp16` | 82 | 5 | 0 | 0.0 |
| `vs-maxbasepower-heldout` | 18 | 1 | 0 | 0.0 |
| `vs-max-base-power` | 14 | 1 | 0 | 0.0 |
| `vs-random-heldout` | 12 | 1 | 0 | 0.0 |
| `vs-random` | 36 | 1 | 0 | 0.0 |
| `vs-simpleheuristics-heldout` | 20 | 1 | 1 | 1.0 |
| `vs-simple-heuristics` | 10 | 1 | 0 | 0.0 |
| `vs-sp-heldout` | 100 | 5 | 2 | 0.4 |
| `vs-sp` | 90 | 5 | 0 | 0.0 |
| `vs-sp16-heldout` | 82 | 5 | 0 | 0.0 |
| `vs-sp16` | 62 | 5 | 0 | 0.0 |

## Evidence checks

On the isolated coding run, the accepted sequence matched the step events. Adding the reward increments in order reproduced the final return and the independent grade. Rejected commands were logged separately and produced no video frame. The monitor found no violations. No paid model or interactive agent was run.

The shared report aggregator was checked with the calibration rows. Removing a task or marking a trial as an environment fault suppressed the full macro. An empty report had no observed score. Duplicate attempts were rejected and different observation profiles formed separate groups. The 16 runnable families had an observed macro of 0.0875 in this batch. The full 18-family macro was absent. The two LLM instances were checked for explicit offline refusal. The held-out sampler matched the native team builder for seeds 0, 1 and 17.

## Scope

- Merged `NJUAgent/main` at `a95d802`. The registry uses the shared client contract. Each task selects `coding`. Agent rationale and aggregation are in the [benchmark README](README.md).
- `python ci_checks/check-games.py` passed for 62 tasks. All 123 common and scoring tests and all 57 tests in `test_game_harbor.py` passed under the respective test environment and Harbor 0.31.0.
- The minimal run used a restricted staging copy, a Docker internal bridge with no default route, the task health check and the Python client in main. Compose supplied the main image, log volume and process. Monitor and main depended on simulator readiness. The monitor sealed before simulator collection. A separate verifier ran with `--network none`. The step-event count matched the final record, the initial frame plus one frame per submission decoded successfully, and `recording.json` reported no error. Resource enforcement was on. The verifier reported a valid live grade, monitor present and no violations.
- Harbor 0.31.0 was retried with restricted networking and an offline calibration controller. The native Harbor restricted launcher was blocked before trial execution on Docker Desktop with WSL2 kernel `6.6.87.2`. Harbor's kernel probe requires `CONFIG_NFT_FIB_INET`, absent here. No unrestricted fallback was used. The Compose run cannot establish that Harbor job results and artifacts agree. Model and privilege-trajectory review were outside this round.

## Earlier Compose validation

The reference programs played against real DeepSeek Flash opponents. These single trials check the protocol and grading. They cannot estimate win rates. Calls include all inference during warm-up.

| Task | Seed | API replies | Public steps | MP4 frames | Native return | Win |
|---|---:|---:|---:|---:|---:|---:|
| vgc-vs-llm-i01-standard | 0 | 9 | 12 | 13 | 0 | 0 |
| vgc-vs-llm-heldout-i01-standard | 0 | 10 | 12 | 13 | 0 | 0 |

The run used Harbor 0.31.0 task staging in restricted mode, then Docker Compose with enforcement enabled. The reference program ran in main. All three application containers lacked a default route and failed the external TCP probe. Main could not resolve the opponent. Neither API credentials nor a Docker socket were provided to the containers. Only the host decision process contacted the provider. The monitor sealed before simulator collection.

Each run ended by native termination. The count of accepted actions and the sum of their rewards agreed with the final record. The decoded video contained the initial frame plus one per action. A separate verifier ran with `--network none`, read-only evidence, one CPU and 1 GiB RAM. Each grade had `result_valid=true`, `graded_by_live=1`, zero infrastructure errors, a present monitor and no resource violations. A fresh offline verifier reproduced the reward record. Flipping only the win flag on an evidence copy invalidated that grade.

The native Harbor launch stopped before execution with `network_mode='allowlist' is not supported`. Docker Desktop on WSL2 kernel 6.6.87.2 lacks Harbor's required NFT_FIB_INET support. That historical run used Compose only. The Harbor run above supersedes this limitation on the tested WSL2 kernel.

Self-checks on the branch covered 62 frozen tasks with `python ci_checks/check-games.py`, 123 common and scoring tests, 57 Harbor integration tests and 5 opponent tests. To reproduce the checks from the repository root with the project installed, run the following commands. The final launch commands require the dedicated host credential and incur API charges.

```bash
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
python game_first_exam/tests/test_game_harbor.py
python game_first_exam/tests/test_game_opponent.py
export RCB_LIMITS_ENFORCE=1
harbor run --game-suite vgc --standard --family vs-llm -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
harbor run --game-suite vgc --standard --family vs-llm-heldout -c configs/harbor/oracle.json --plugin game_harbor:GameRecords -y
```

Both Showdown replays recorded a Player 2 win. No invalid joint action warning appeared.
