# Sushi Paws · Conveyor Clash

This suite plays a single round of [Clyde Junior's game](https://github.com/clydejuniorscripts/sushi-paws-conveyor-clash/tree/3b01b4af9c11913206943eb696a863a3c64c87a9) (MIT) against its built-in AI. [Play the browser version](https://clydejuniorscripts.github.io/sushi-paws-conveyor-clash/).

## Running the game

The first Docker build needs internet access. The installer retrieves the pinned source archive and the required Three.js 0.180.0 modules, verifies their SHA-256 checksums and retains the MIT notices. The package and dependency install scripts never run. To prepare a native checkout, use Node.js 18 or later, install the Python requirements, run `python runtime_files.py /path/to/empty/directory` from here, then set `SUSHIPAWS_PATH` to that directory. Sessions verify the complete build on startup and run offline.

`diner.mjs` calls the original game methods for movement, dish selection, AI, bonuses, combos and end-of-round ranking. It replaces wall-clock rendering with a fixed 60 Hz clock and supplies a seeded random stream. The graphical scene manager is disabled, UI, sound, particles and saves are inert, and the countdown is automatic. Cosmetic random draws can differ from a browser session. The overhead recording is a separate drawing of the observation, with native coordinates, servings and standings.

## Interface

Each decision holds a direction for a quarter second. Use `wait` or `d0` through `d15` in clockwise steps of 22.5 degrees from right. Optional suffixes are `+dash` on the first tick, then `+eat` on tick 15. The native timer crosses zero on tick 4501, so the last decision of a full match advances one tick. Each command returns the four cats, the conveyor, scores, active effects, latest completed bite and objective. The exam instructions include the scoring and control details.

`metric_rules.py` checks the simulator's completed bite history, chain lengths, score changes, ranking and game clock. A Golden Plate bonus adds points independently of Golden sushi. Each trial runs the entire round. Ties use the original stable ranking with the player first. Each seed initializes the gameplay stream before the game starts, changing dishes, bonuses and AI choices.

## Standard evaluation

[Version 4.0.0](../../tasks/sushipaws/README.md) runs 5 independent trials. Five seeded 75-second rounds vary the conveyor, bonuses and rival choices. Each allows 150 seconds for the agent to play using the public client.

Your final place earns 50, 20, 10 or 0 points for first through fourth. Add your percentage of all four scores, capped at 50 points. For example, second with a 25% share earns 45/100. Before the round ends, only the share counts, multiplied by elapsed ticks divided by 4501. You must eat at least one scoring dish to earn any points, even if a random bonus awards points.

The suite averages `round_score` across trials on a 0–1 scale. Only 1 sets win and success.
Step rewards are changes in the current score. Agent time includes planning and tool calls.
Each run starts from a fresh native state and is reproducible with its published seed.

Run `bash game_first_exam/tests/benchmarks/sushipaws/verify_harbor.command` with Docker
and the project Harbor environment active to check all reference routes and a zero-score control.
