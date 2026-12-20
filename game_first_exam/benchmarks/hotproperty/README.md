# Hot Property

[Hot Property by Edu Lazaro](https://github.com/edulazaro/hot-property) is a firefighting game set in Ordino, Andorra. In the [browser release](https://edulazaro.itch.io/hot-property), a suspended bucket supplies the helicopter. Wind carries both water and embers, and smoke damages the aircraft. Each of these five missions starts with the original burning window and a full 200-litre bucket.

## External game dependency

The [MIT licence](https://github.com/edulazaro/hot-property/blob/19857b3c8086eae47267ecdb8b1665fd1e27fdc4/LICENSE.md) covers the game code. The [author excludes the music](https://github.com/edulazaro/hot-property/blob/19857b3c8086eae47267ecdb8b1665fd1e27fdc4/README.md#license). This repository contains the benchmark driver, tests, grading rules and independent incident diagram. The simulator omits the music, assets, browser shell and original renderer.

At build time `runtime_files.py` verifies SHA-256 for the [fixed revision](https://github.com/edulazaro/hot-property/tree/19857b3c8086eae47267ecdb8b1665fd1e27fdc4) and TypeScript 5.9.3 archives before reading any members. It transpiles the constants, layout, state, logic, texts and types modules to ES2022 and adds explicit extensions for Node module resolution. The installation retains the compiled modules and MIT notice. The adapter verifies the build digest at startup. Cold builds need GitHub codeload and the npm registry. Archive and dependency errors are setup failures.

Docker prepares the engine automatically. For standalone tests use Node.js 18 or later and the Python packages in `requirements.txt`. Install from this directory into an empty external cache and leave the variable set for tests.

```sh
export HOTPROPERTY_PATH="$HOME/.cache/hotproperty"
python runtime_files.py "$HOTPROPERTY_PATH"
```

## Controls and evidence

The driver creates a new native state and calls `resetGame` with the default fire. One decision feeds up to 30 keyboard control records into the original 60 Hz `update` loop. Directional keys can be held for 5, 15 or 30 ticks per axis. All native calls to Math.random, including particle and sound choices, share a deterministic linear congruential sequence initialized from the published mission seed. Identical inputs reproduce the same wind, fires and vehicle arrivals. The engine stops at the start of the native loss sequence so the last input can be shorter.

The agent sees rounded flight and bucket data, current wind, active windows, wet or burnt windows, property totals and vehicle positions. The observation omits future wind targets, random state, ignition clocks and the supply stop before parking. Window values contribute to the native score on extinguishing or burning out. Every successful suppression counts, including the ground crew's work and repeat visits. A temporarily clear skyline can soon receive another ember.

The verifier checks the clock, incident counts and values, aircraft and property losses, delivery window and water balance. Each award entry gives the decision, fires extinguished, value saved, windows burnt and value lost during that decision. Property values use thousands of euros. The starting supply plus actual river intake plus the net increase from a truck swap, minus water poured, must equal water remaining.

The recording uses a separate diagram built from public observations. Blue windows indicate wet flats. Crosses mark losses. Flames and smoke are schematic. The plotted water samples show every fifth live drop. The values on the right compare progress with the mission thresholds at the current decision.

## Flight conditions

Each mission uses a different wind and ember stream. The aircraft, apartment
prices and initial incident are fixed. The ledger reports values in thousands
of euros. Active exposure sums the native prices of burning windows. A new
ignition can reduce the rescue score. The run stops at full credit, native
failure, the decision limit or the agent deadline.

## Standard evaluation

[Version 3.0.0](../../tasks/hotproperty/README.md) runs 5 independent trials. Five seeded missions allow 158 decisions and 180 seconds of agent time each.

Earn up to 50 points for property. Divide the value saved by the larger of €60 million and the sum of saved, lost and currently burning values, then multiply by 50. Earn up to 30 points in proportion to fires extinguished, reaching 30 at 18 fires. Add 10 points at level 2 and another 10 at level 3. Native failure forfeits only the level points. You must pour water and register at least one extinguished fire to earn credit.

The suite averages `rescue_score` across trials on a 0–1 scale. Only 1 sets win and success.
Step rewards are changes in the current score. Agent time includes planning and tool calls.
Each run starts from a fresh native state and is reproducible with its published seed.

Run `bash game_first_exam/tests/benchmarks/hotproperty/verify_harbor.command` with Docker
and the project Harbor environment active to check all reference routes and a zero-score control.
