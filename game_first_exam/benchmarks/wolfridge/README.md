# Wolf Ridge Snowboard

These [five exams](../../tasks/wolfridge/README.md) use the single-player snowboard in [Wolf Ridge: Ski & Snowboard by Om Life Games](https://omlifegames.itch.io/wolf-ridge). The [developer's notes](https://omlifegames.itch.io/wolf-ridge/devlog/1797079/wolf-ridge-is-out-a-winter-downhill-game-you-can-play-in-your-browser) describe the four stages. Every run starts with a fresh rider profile on the first slope. Rails earned by playing previous sessions are unavailable.

## Native execution

The simulator build requests the HTML5 release and Three.js from the publisher's public itch.io hosting. `runtime_files.py` checks both SHA-256 hashes. These external dependencies are excluded from the repository and retain their original terms. A cold build requires network access to the upstream release. If the release disappears or changes, setup fails. Do not classify setup errors as a player's loss.

The driver uses the game's own capture clock, keyboard handlers and run state. It sets snowboard mode, disables sound, starts one run and advances the original countdown until play begins. The countdown transition includes the first 1/30 second of motion. The decision clock starts at that point. Each decision advances up to nine frames at 30 Hz. A tap releases Space after one frame. A hold can bridge decisions. The terminal frame ends the command early. The driver keeps the original physics, course generation, damage, trick combinations, pickups, stage progression and automatic recovery. Revive, pause, profile changes, restarts and multiplayer are unavailable.

Node supplies a minimal document, an inert WebGL renderer, a fixed date and a deterministic random stream seeded separately for each exam. The author-provided capture mode disables scheduled browser frames. The headless host also skips two purely visual mesh updates in memory. The native test compares all observed fields on the introductory run with both mesh updates enabled. The observation is structured rider telemetry plus local objects within 90 m ahead, 2 m behind and 23 m of the centreline. Positions use three decimals and the score uses whole metres. Health is rounded down. A hash of the input history distinguishes trajectories with matching telemetry. The recording shows one original diagram per decision plus the initial frame. Distant and pale roadside trees are scenery. The dark obstacles, rider movement and scores come from live telemetry.

## Scoring

Ride until native game over or the 650-decision safety limit. Recoverable crashes cost health and play continues. Reaching either target never ends a run. Score = 0.45 × min(distance / distance target, 1) + 0.55 × min(points / points target, 1). The native points include distance, ten points per coin and banked tricks. The game keeps earned score after the last crash. Public cutoffs use the same formula on the last state recorded by the simulator.

Each step rewards the change in performance. Both targets must be reached for full credit. The verifier checks the clock, damage history, terminal status, point decomposition and final score.

## Host setup

The standard Docker flow prepares its own dependencies. For standalone local tests use Node.js 18 or later with the Python dependencies in `requirements.txt`. Run these commands from the benchmark directory with an external cache.

```sh
export WOLFRIDGE_PATH="$HOME/.cache/wolfridge"
python runtime_files.py "$WOLFRIDGE_PATH"
```

## Standard evaluation

[Five equally weighted runs](../../tasks/wolfridge/README.md) span different procedurally generated courses. All reference runs reach native game over. The zero control observes the opening without taking an action. Coasting earns partial credit for the distance actually travelled. Suite 3.0.0 uses the continuous performance metric.

Run `bash game_first_exam/tests/benchmarks/wolfridge/verify_harbor.command` with the project Harbor environment active and Docker running. This checks all five wins, a losing control and recordings without a model call.
