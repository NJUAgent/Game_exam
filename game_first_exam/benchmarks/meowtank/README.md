# Tank Battle

The single development task `meowtank-bot-i01-standard` uses Harbor 0.31.0,
`game-submission/1.0` and the shared [collected files contract](../../../scripts/benchmark_tools/collected_files.py).
Its only Agent type is **coding**. Each participant has 1,800 wall-clock seconds
to develop, test and save one C++20 file at `/app/output/bot.cpp`. During play the
compiled program receives the public `tank::State` and a seat number, then
returns three simultaneous commands per turn. There is no live model-action
loop, RGB input or mouse/keyboard interface. The HTML viewer is for replay.

## What runs

* [Upstream Tank](https://github.com/chen-006/meow-ai-arena/tree/90d26ce8e710f27e0d7b200172630c8a41722c7b/tank/workspace)
  supplies the MIT-licensed SDK, baseline, starter, rules and viewer. See
  `kit/UPSTREAM.sha256`. The starter comes from `submission/bot.cpp`.
  `core.run_match` drives `engine.Game`, which delegates every transition to
  `judge/referee.cpp` and `tank.hpp`. There is no frame sampling, real-time
  rendering or change to movement, damage, tiebreaks or the 300-turn cap.
* Practice uses a separate read-only `sim` service. The baseline source and
  executable stay out of the participant image. The bounded HTTP/1.1 protocol accepts
  a practice seed, style, seat and turn replies. It returns public states and
  replays with opponent diagnostics and CPU timings removed. One connection
  carries a single match. The HTTP host identifies `sim` to Harbor. The CLI, service
  and development copy of the generator enforce seeds in [0, 2^32). The four
  styles are available explicitly or by seed modulo four. Practice is unscored.
* The suite runs with `--game-network restricted`. The framework stages the
  public source task on a trial-local isolated network. The participant can
  reach `sim` and any explicitly approved model endpoint. No external service
  is needed for gameplay. Do not run the raw source task in public mode for
  evaluation. The non-root participant has 2 CPUs, 2 GiB RAM, 256 processes
  and 4 GiB of writable storage. The opponent has 1 CPU, 1 GiB RAM and 64
  processes. Only the generated monitor uses host PID/cgroup observation.
* Collection seals the monitor, stops participant processes and closes the
  practice endpoint. The separate offline verifier sanitizes the output,
  checks a single regular file (1 byte to 1 MiB) and compiles as an unprivileged
  UID with the original SDK. The adapter uses the shared sandbox limits and
  adds `tank_main.cpp` to the build. It never launches the bot. Harbor's
  `buildable` score is 1 for success and 0 for an invalid submission. The
  one-task reducer measures eligibility only.
* `series.py` coordinates two independent restricted suite runs. It checks
  GameRecords, enforced monitoring, instance and source hashes and matching
  verifier images before rebuilding. The extra coordinator is needed because
  each Harbor job sees only one submission. Bot processes run separately
  without network, Linux capabilities or writable root filesystems, with
  512 MiB RAM and 64 processes each. The formal transport measures cgroup v2
  CPU time across threads. Budgets are 2,000 ms on startup including the
  first decision and 50 ms thereafter, with 4 s and 2 s wall safeguards.

## Competitive result

Prepare a fresh salted commitment before either job. Keep the private run
directory off all participant mounts. Official seeds are distinct and in
[2^62, 2^63). The schedule stays private until play finishes. The range check
on the practice kit is a convenience for local simulations. Secrecy relies
on the unpredictable private schedule, since participants can write generators.

Play four open, four brick, four water and three steel maps twice each,
swapping seats. There is no mid-series feedback. The native referee awards
1 for a win, 0.5 for a draw and 0 for a loss. One surviving base wins.
For simultaneous destruction or the turn cap, compare base HP, kills and
stars eaten in order. Three consecutive bad replies or exit forfeit a game.
Simultaneous forfeits draw. A single invalid entry loses the series to a
valid entry. Two invalid entries produce no winner.

The higher 30-game sum wins. Equal totals draw. There is no cross-task or
single-player strength ranking. Before publishing, replay each game from
the sealed seed and check identity, seats, actions, terminal state and both
points. Missing games leave the series incomplete. Duplicates and inconsistent
records are rejected. An infrastructure failure retries the same game once.
A failed retry cannot award a win. The viewer's `consistent` flag compares
final state text only.

## Running

Use the repository's editable install on a trusted Linux host with Docker
Compose v2, host-visible cgroup v2 and a C++20 compiler. Prepare the pinned
images before scheduling. The oracle exercises practice and submits the
starter without a model. From the repository root run

```bash
tank=game_first_exam/benchmarks/meowtank
harbor run --game-suite meowtank --standard --game-network restricted \
  --game-agent-type coding -c configs/harbor/oracle.json --show-instruction
RCB_LIMITS_ENFORCE=1 harbor run --game-suite meowtank --standard \
  --game-network restricted --game-agent-type coding -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords -y

run="$(mktemp -d)/series"
docker pull "$(PYTHONPATH="$tank" python -c 'import isolated; print(isolated.RUNTIME)')"
python "$tank/series.py" prepare "$run"
python "$tank/series.py" develop "$run" \
  --a configs/harbor/oracle.json --b configs/harbor/oracle.json
python "$tank/series.py" official "$run"
```

The oracle stores practice JSON and HTML under the trial’s `agent/` directory.
Each slot retains its Harbor job, `game-provenance.json`, `runtime-images.json`,
resource records, verifier verdict and artifacts. The trusted host retains
`official/match.json`, `games.csv`, `games/*.json`, hashes and the revealed
schedule. Keep raw submissions and logs private. To render a game, copy
`kit/vendor` into a writable review directory and run
`python arena.py html /path/to/game.json --out replay.html` there.

## First-stage checks

```bash
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
python -m unittest discover -s game_first_exam/tests -p test_game_harbor.py
python game_first_exam/benchmarks/meowtank/test_meowtank.py
(cd game_first_exam/benchmarks/meowtank/kit && sha256sum -c UPSTREAM.sha256)
```

The Harbor 0.31.0 run at `75734bc` used two separate Oracle jobs with
`--game-network restricted`, `--game-agent-type coding`, enforced monitoring
and no model endpoints. Both used the prepared main, sim and verifier
images. All 45 frozen tasks passed the game check. The common runner passed
116 tests, the Harbor module 57 and the Tank suite 13.

| Stage | Oracle A | Oracle B |
| --- | --- | --- |
| Harbor trial suffix | `gRUGxyi` | `uMt5mHw` |
| Practice on public seed 8 | baseline won in 36 turns | baseline won in 36 turns |
| Sealed monitor samples / violations | 4 / 0 | 4 / 0 |
| Peak sampled CPU / GiB / processes | 0.72 / 0.146 / 7 | 0.89 / 0.144 / 7 |
| Offline eligibility / fresh regrade | 1 / 1 | 1 / 1 |
| Official wins / draws / losses | 15 / 0 / 15 | 15 / 0 / 15 |

Each job produced a complete GameRecords report, image and provenance
records and a JSON and HTML practice replay. Fresh offline verifiers
rechecked both sealed sources and resource records. The grades and metrics
matched. Both Oracles submitted the same public starter with SHA-256
`08715287f91f232a1ca48594666c2253a032ac9c89cf08f8b97b3d92a9aa31e4`.
This run tests integration and seat swapping. It does not measure model strength.

The fresh 15-map schedule had SHA-256
`8ec4a47553d519d77e2643c29d5dab79a50e9edab309272af4134abb71c1fa3e`.
Both builds and all 60 bot containers ran offline with read-only root
filesystems. All 30 games finished on the first attempt with zero faults.
The series ended 15-15 over 1,860 turns (450 open, 378 brick, 698 water,
334 steel). Per-turn cgroup CPU readings stayed within budget.

All 14 upstream hashes matched. A separately compiled upstream referee
replayed both practice games and all 30 official games, checking starting
states, orders, results and signatures. Both practice HTML files reproduced
byte for byte. All 30 official replays expanded to the expected frame
counts. Scores reconstructed from the native results agreed with the CSV
and series verdict. Removing a game left the series incomplete with no
winner. Duplicate games, conflicting points and seat mismatches were rejected.
