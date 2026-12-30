# GameDojo

Web-game boss fights from [THUSI-Lab/GameDojo](https://github.com/THUSI-Lab/GameDojo) (arXiv 2611.30771) run through the Game Exam client.

- **Engine**: `bossbench` (gymnasium + Playwright web games), RGB 854x480, engine clock 60 Hz.
- **Action for compact tasks**: discrete actions, text form `head=label; head=label`; missing heads default to option 0 (the no-op). The full head/option table is exposed in `spec()["compact_actions"]`.
- **Timing**: `paused` is action-stepped. `virtual_rt` and `wallclock_rt` are the engine's native real-time modes and hold no-op packets while the agent thinks; they are separate from Game Exam's `realtime` scheduler.
- **Scoring**: `boss_damage` is the primary metric, from 0 to 1. Removing 65% of the boss health earns 0.65 even in a loss. The suite averages fights within each game and weights the three games equally. The win flag is tracked separately.

## Notes and deviations

- The engine uses [GameDojo commit 034aa96](https://github.com/THUSI-Lab/GameDojo/tree/034aa9602a7ace355079f051b10ad8941ff1ac54) and the [web bundle and bossbench files at revision f6e5d74](https://huggingface.co/datasets/THUSI-Lab/GameDojo/tree/f6e5d7408cd9352fcf8bd43afc2a638b58212e16). Playwright Chromium and Node.js are runtime requirements.
- 3D cases (Minecraft) need an OpenGL context and are excluded from this suite.
- `success` is the native `win` outcome only; a time-out that still damaged the boss counts as a loss, not a success.

## Difficulty ladder

The 13 original cases use difficulty 0.5. Needle Warden also includes the game's declared easy (0.0) and hard (1.0) tiers. The three variants use the same seed, action mode, observation profile, time limits and scoring. The episode ends when the engine reports an outcome or the public budget expires. Reference actions are generated offline using the upstream scripted controller, projected into the public compact action space where applicable, then replayed without privileged state.

## Independent scoring

The simulator seals the last native snapshot's `boss_hp` and `boss_max_hp` alongside the reported damage. These values stay out of the agent's RGB observations. The isolated verifier recomputes `fraction = 1 - max(boss_hp, 0) / boss_max_hp` and checks that `boss_damage == round(fraction, 4)`. The native game checks boss death before player death, so a simultaneous knockout is a win. The Terraria tasks start at night. Dawn falls after 540 seconds, beyond the 300-second native cap, so the Eye of Cthulhu cannot flee at dawn in these tasks. Losses and timeouts retain damage credit.

The native policy uses sparse rewards. Each nonterminal packet earns zero. A win earns 1, and a loss or native timeout earns `round(-1 + fraction, 4)`. The verifier checks each reward, the total return and whether the outcome matches the native end flags. A public cutoff requires a nonempty trace and zero native return. Exiting an unfinished fight early is invalid.

For all endings, `trace_sha256` binds the ordered action, reward and native state fingerprint of each accepted packet to the last boss HP pair. The verifier compares the trace to the sealed result and checks instance identity, request IDs, counts and episode boundaries. This checks consistency of records collected from the isolated simulator. The verifier does not replay a second browser. Older runs lack the raw HP fields and require a rerun.

## Checking the references

Run the tests in the benchmark's pinned environment. For each task the reference check also resets a separate upstream environment at the same seed, replays the same public actions and compares RGB frames, state fingerprints, rewards and termination at every step. It checks the legitimate grade and rejects a copy in which only `metrics.boss_damage` changes from 1 to 0.

```bash
bash game_first_exam/tests/run.sh gamedojo
# Only the 428-step Terraria regression
python game_first_exam/tests/benchmarks/gamedojo/check_references.py 'gamedojo-eater-of-worlds-*'
```

In the four Terraria tasks the interface accepts one six-substep key and mouse packet. Inspect `spec()["controls"]` for these tasks. Compact cases use `spec()["compact_actions"]`. The simulator runs at 60 Hz and consumes a packet every 200 ms. The native engine declares a 300-second cap. The engine controls termination.

The Needle Warden references use 151, 330 and 1,114 packets at the easy, normal and hard settings. These are reproducible paths and carry no claim of optimality.

The simulator limits the video encoder and filter to one thread apiece. This protects the existing 128-process limit while the browser runs. Recording remains separate from scoring.

Run the complete isolated client and verifier through Harbor with a fresh job name.

```bash
harbor run --game-suite gamedojo --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir "$PWD/jobs" --job-name "gamedojo-oracle-$(date +%Y%m%d-%H%M%S)"
```
