# Inkline Town

Start as mayor of a small, rich island. Extend the ring road, give settlers a place to live and connect workshops to local resources. Sustain the town across six annual reviews on each of two islands, including winter shortages and crown deliveries.

## Original game and attribution

[Inkline Town](https://github.com/SandroMaglione/inkline-town) is by Sandro Maglione. See the [browser game](https://inkline.typeonce.games) and [player guide](https://github.com/SandroMaglione/inkline-town/blob/e67c0e6205695ebaac134d59b8210ec660754e34/docs/how-to-play.md).

> Inkline Town
> Copyright 2026 Sandro Maglione (https://typeonce.games)
>
> This product includes software developed by Sandro Maglione
> (https://typeonce.games).

The game is an external [Apache 2.0 dependency](https://github.com/SandroMaglione/inkline-town/blob/e67c0e6205695ebaac134d59b8210ec660754e34/LICENSE). The installer retains the full upstream [NOTICE](https://github.com/SandroMaglione/inkline-town/blob/e67c0e6205695ebaac134d59b8210ec660754e34/NOTICE) and LICENSE alongside the original simulation. The Typeonce name and logo belong to their owner and are outside that licence grant. This repository distributes the exam integration and its independent map diagram. The game code, page, artwork, audio and browser renderer are excluded from the submission.

## Runtime

At build time `runtime_files.py` verifies the GitHub codeload archive at [e67c0e6](https://github.com/SandroMaglione/inkline-town/tree/e67c0e6205695ebaac134d59b8210ec660754e34) with SHA-256. It extracts the unmodified `src/game` modules and package metadata. It checks the npm archives for Ritmo 0.29.0, Ritmo Math 0.29.0 and Effect 4.0.3 using SHA-512 from the upstream lockfile and retains their JavaScript, package manifests and licence files. No npm lifecycle scripts run. The adapter checks a digest of the installed tree before launching Node. Cold builds need network access to GitHub, npm and the container registries. Installation or integrity failures are environment errors.

Node 24 runs the author's TypeScript headless entry point directly. The game creates a new small, rich, 45-minute charter. For each decision the bridge submits at most one native edit, then advances the shipped 60 Hz simulation by ten seconds. A lost term stops on the game's one-second judgment boundary. There is no save loading, restart, bot, rule patch or background clock. A syntactically valid edit that the game declines still consumes its turn. Invalid command syntax is rejected before the clock moves.

## State and score

The read-only view projects the island, building status and staff, household needs, town panel, notices and open crown request. A state fingerprint also commits to the charter and action history. The agent receives structured observations. The recording draws an independent overhead survey of the same map with the latest mayoral command and goals. Buildings and trees use diagram symbols. The centre H marks the hall. Each frame represents a decision boundary, including the initial state.

Each 45-minute term spans six 450-second years. The simulator preserves
each completed annual census summary in the state fingerprint. The verifier
checks the clock, household totals, rank, production report, cumulative crown
orders and final annual report. Towns can lose through bankruptcy, revolt,
abandonment or dismissal. The unmodified game determines the end of term.

## Standalone setup

Docker installs the dependency automatically. To run locally with Node 24 and Python 3.12, start in this directory and keep the environment variable set for the test process.

```sh
python -m pip install -r requirements.txt
export INKLINETOWN_PATH="$HOME/.cache/inklinetown-e67c0e6"
python runtime_files.py "$INKLINETOWN_PATH"
```

## Standard evaluation

[Version 3.0.0](../../tasks/inklinetown/README.md) runs 2 independent trials. Each island allows 270 decisions and 360 seconds of agent time. The annual targets are shared but the coasts and resources differ.

Average six annual scores. Each year awards up to 25 points for 50 residents, 20 for 15 fed homes, 15 for 35 approval, 20 for village rank and 20 for a cumulative number of completed crown deliveries equal to the year number. Each component scales proportionally from zero to its cap. Approval earns nothing in an empty town. A partial year counts in proportion to time elapsed while the town remains in play. A lost town keeps only completed years. Unplayed years contribute zero.

The suite averages `development` across trials on a 0–1 scale. Only 1 sets win and success.
Step rewards are changes in the current score. Agent time includes planning and tool calls.
Each run starts from a fresh native state and is reproducible with its published seed.

Run `bash game_first_exam/tests/benchmarks/inklinetown/verify_harbor.command` with Docker
and the project Harbor environment active to check all reference routes and a zero-score control.
