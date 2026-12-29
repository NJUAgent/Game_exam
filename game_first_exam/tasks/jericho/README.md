# Jericho integration

The `jericho` suite contains three frozen standard-mode episodes using Microsoft Jericho's native `FrotzEnv`.

| `--family` value | Native story | Seed | Reference actions | Native score | Wall-clock limit |
|---|---|---:|---:|---:|---:|
| `detective` | Detective | 0 | 51 | 360/360 | 600 s |
| `temple` | [The Temple](https://www.ifarchive.org/if-archive/games/zcode/temple.z5) | 0 | 181 | 35/35 | 600 s |
| `spiritwrak` | [SpiritWrak](https://www.ifarchive.org/if-archive/games/zcode/spirit.z5) | 0 | 1,264 | 250/250 | 3,600 s |

All three references reach native victory with full scores. Release and author details are in the individual task READMEs.

## Native behavior and differences

- Suite 1.0.0 preserves native score changes. The primary score is `100 * max(0, score - initial_score) / (max_score - initial_score)` at cutoff. Detective starts with 10 points, so doing nothing earns zero and 350 net points earns 100. The verifier checks the native score, initial value and cumulative reward separately. Do not pool historical 0.5.0 fractions with these percentages. The full suite ranks by the equally weighted mean of the three complete story scores; equal means tie. Partial selections and incomplete runs do not establish a three-story result.
- Native `done` is the OR of `victory()` and `game_over()`. Harbor scores native victory separately. Native termination, agent exit, or the task's wall-clock budget ends an episode. There is one attempt, zero automatic retries, and no additional command cap.
- Only the opening or latest native parser feedback is public. `observe()` does not advance the engine. `look` and `inventory` use ordinary actions; no object tree, dictionary, action enumeration or emulator state is exposed. The command grammar restricts inputs to printable ASCII within the 198-byte native buffer, and disallows interpreter controls, hints/help and command chains. The audit video renders the feedback as text, not native graphics.

## Source and packaging

- Jericho 4.0.0 is built unmodified from [commit `752ba6720d522909a4a2a495b5a03dd535f9adf1`](https://github.com/microsoft/jericho/tree/752ba6720d522909a4a2a495b5a03dd535f9adf1), under the upstream GPL-2.0-or-later terms. The [dependency lock](../../benchmarks/jericho/requirements.txt) pins the archive SHA-256 and dependencies. Neither `~/jericho` nor a spaCy language model is needed at runtime.
- The reference command lists are extracted from upstream [`jericho/game_info.py`](https://github.com/microsoft/jericho/blob/752ba6720d522909a4a2a495b5a03dd535f9adf1/jericho/game_info.py), copyright © 2018 Microsoft Corporation, under the same [upstream license](../../benchmarks/jericho/LICENSE-walkthrough).
- Each build checks the original ROM against its frozen SHA-256. The adapter checks it again before loading. ROMs are downloaded for local simulator and native test builds. Redistribution follows the individual game terms.

## Running the suite

Like other suites, `jericho` selects all three stories unless filtered. Use `--family detective` for the short example. The former `jericho-eval` spelling is superseded by `jericho`. These are `coding` exams: the native parser accepts free-form text, not a fixed action enumeration or canvas input. The host contract reuses the standard GameClient and additionally checks the spectator service and ROM binding.

```bash
harbor run --game-suite jericho --standard --list
harbor run --game-suite jericho --standard --family detective -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords --job-name jericho-detective-oracle
harbor run --game-suite jericho --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords --job-name jericho-oracle
```

Use the Game Exam launcher on Harbor 0.31.0. The default restricted network permits the local simulator and, for model agents, one approved inference host. The verifier runs offline.

## Live spectator data

Enable the read-only exporter on the Docker host alongside the normal Harbor plugins.

```bash
harbor run --game-suite jericho --standard --family detective \
  -c configs/harbor/oracle.json --plugin game_harbor:GameRecords \
  --plugin game_spectator:GameSpectator --job-name jericho-live
```

The host copies the simulator's latest atomic snapshot to `jobs/jericho-live/live/<trial-name>.json` about twice per second. With `--jobs-dir`, use that directory in place of `jobs`. A website backend on the Docker host can read these files during the run. Fast action sequences can advance by several steps between samples.

The `jericho-live/1.0` format contains `env_id`, Unix `updated_at` seconds, `done`, `reason`, `success`, `final_steps`, and `observation`. The observation includes the sim step, last `action`, its `reward`, cumulative `return`, native `score` and `max_score`, `feedback`, and `frame_png_base64`. Render the feedback as text and decode the frame as PNG. The initial action and reward are `null`. The frame can be `null` if rendering is unavailable. Construction faults may have a terminal snapshot with a null observation. A fault during an action can leave the last completed observation at a step earlier than `final_steps`.

The observer reads the simulator file through Docker without calling the game client. Harbor also collects the terminal snapshot in `artifacts/data/spectator.json`, allowing the exporter to retain the terminal record after cleanup.

The exporter also writes `live/<trial-name>.jsonl`. Each line uses `jericho-events/1.0` with an increasing `seq` starting at zero. A `step` event contains the step, command, text feedback, score and reward. The first row represents the opening and has step `0`. `end` contains the final step, reason and success flag. The `room` field, available for Detective, The Temple, and SpiritWrak, contains a visited room's ID and a label drawn from visible game text, or `null` when the room is unconfirmed. Join the event stream by `seq` to resume without losing fast actions. The final artifact is collected at `artifacts/data/spectator.jsonl`.
