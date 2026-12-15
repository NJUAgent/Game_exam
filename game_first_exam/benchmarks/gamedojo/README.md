# GameDojo

Web-game boss fights from [THUSI-Lab/GameDojo](https://github.com/THUSI-Lab/GameDojo) (arXiv 2611.30771) behind the Game Exam adapter contract.

- **Engine**: `bossbench` (gymnasium + Playwright web games), RGB 854x480, engine clock 60 Hz.
- **Action for compact tasks**: discrete actions, text form `head=label; head=label`; missing heads default to option 0 (the no-op). The full head/option table is exposed in `spec()["compact_actions"]`.
- **Timing**: `paused` is action-stepped. `virtual_rt` and `wallclock_rt` are the engine's native real-time modes and hold no-op packets while the agent thinks; they are separate from Game Exam's `realtime` scheduler.
- **Scoring**: `boss_damage` is the primary metric, from 0 to 1. Removing 65% of the boss health earns 0.65 even in a loss. The suite averages fights within each game and weights the three games equally. The win flag is tracked separately.

## Notes and deviations

- The engine bundle (`environments/games/web/**`) is downloaded from the Hugging Face dataset `THUSI-Lab/GameDojo` at a pinned revision; it is not committed here. Playwright Chromium and Node.js are runtime requirements.
- 3D cases (Minecraft) need an OpenGL context and are not part of the first freeze.
- `success` is the native `win` outcome only; a time-out that still damaged the boss counts as a loss, not a success.

## Difficulty ladder

The 13 original cases use difficulty 0.5. Needle Warden also includes the game's declared easy (0.0) and hard (1.0) tiers. The three variants use the same seed, action mode, observation profile, time limits and scoring. The episode ends when the engine reports an outcome or the public budget expires. Reference actions are generated offline using the upstream scripted controller, projected into the public compact action space where applicable, then replayed without privileged state.

## Checking the references

Run this from the checkout root in an environment with the benchmark's native dependencies. This check validates the initial fingerprint, public action grammar, step budget, terminal success and metrics.

```bash
python game_first_exam/tests/benchmarks/gamedojo/check_references.py '*-standard'
```

In the four Terraria tasks the interface accepts one six-substep key and mouse packet. Inspect `spec()["controls"]` for these tasks. Compact cases use `spec()["compact_actions"]`. The simulator runs at 60 Hz and consumes a packet every 200 ms. The native engine declares a 300-second cap. Nine legacy compact prompts previously reported 180 seconds. Version 0.2.1 corrects the displayed cap and corresponding tick metadata. The engine controls termination.

If the 600-second session or overall action budget expires while the engine reports no outcome, the verifier accepts partial damage only with a consistent, finalized nonempty episode trace. Missing steps, mismatched fingerprints, contradictory wins and simulator errors cannot earn a valid grade. Run `test_budget_trace.py` in the same test directory for the cutoff regression cases.

The Needle Warden references use 151, 330 and 1,114 packets at the easy, normal and hard settings. These are reproducible paths and carry no claim of optimality.

The simulator limits the video encoder and filter to one thread apiece. This protects the existing 128-process limit while the browser runs. Recording remains separate from scoring.

Run the complete isolated client and verifier through Harbor with a fresh job name.

```bash
harbor run --game-suite gamedojo --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir "$PWD/jobs" --job-name "gamedojo-oracle-$(date +%Y%m%d-%H%M%S)"
```
