# Soccer Arena

Soccer Arena 1.3.0 runs on Harbor 0.31.0. Both tasks target `coding`. The agent writes a self-contained JavaScript `decide(view)` and uses a shell to test or install it. The program receives team-relative state at a target of 10 Hz, including both teams, the ball, possession, restarts and score. It returns orders for up to eleven players. Neither task supplies a screen, a direct model action loop or a computer-control interface.

| Task | Harbor interaction | Agent budget | Official play |
| --- | --- | --- | --- |
| `agent-duel` (primary) | `standard`, two separate development jobs | 1,800 s each | The offline verifier seals `/app/output/submission/brain.js`. Each match loads both sealed entries into fresh workers. Development permits accelerated 20 s or 300 s halves against the fixed opponent, a second script or the same script. |
| `vs-baseline` (auxiliary) | `realtime`, one fresh job per leg | 900 s per job | The upstream starter plays from kickoff. Time advances during coding, validation and live swaps. No practice or reset. New submissions stop at session end. A pending swap may still activate before full time. |

## Running an event

Use Python 3.12 with the repository package installed, Docker with Compose and the containerd image store, and Node.js 22.23.4 on the referee host. Keep each event in a new directory outside the checkout. `harbor run --game-suite soccer-arena --for-agent-type coding --list` discovers the tasks. Use `--show-instruction` with `--standard` or `--realtime` for the staged prompt.

The entry point for scoring is `scripts/run_soccer.py`. A single Harbor reward describes collection only. The coordinator pairs independent submissions or starts a live opponent, then checks the actual games. A standalone Harbor trial cannot produce a match score.

```bash
python scripts/run_soccer.py agent-duel --profile-a configs/harbor/oracle.json --profile-b configs/harbor/oracle.json --smoke-leg home --output /path/to/duel
python scripts/run_soccer.py vs-baseline --profile-a configs/harbor/oracle.json --smoke-leg home --output /path/to/live
```

Use `--smoke` for one mirrored pair or `--smoke-leg home` or `--smoke-leg away` for one leg. These controls retain native match length and are excluded from ranking. Omit both switches to play the full schedule. `--referee-docker-host` can select a separate Docker daemon for policy workers. Profiles use Harbor schema 2, a single agent, one sample and no Harbor retries. `oracle` and `nop` are test controls.

## Engine and scoring

[Sourced from the upstream benchmark](https://github.com/nehamjain10/soccer-arena/tree/63f47a9e06017b21ff7fad86b2e3e075493249a6/bench). `SOURCE.json` pins the upstream commit and native files including the roster. `play.js` uses `ArenaMatch`, `MatchStats`, the native orders, recording format and 60 Hz engine. Each half lasts 300 timed seconds plus stoppages. The final clock reads 90 game minutes. The simulator runs headless and writes 30 Hz replays. The referee replaces the untrusted strategy process with a read-only offline Docker worker per team. It does not change physics or the in-game decision budget. A separate offline worker validates live updates. Live play retains native rollback. A rollback in sealed play ends that leg as a policy failure.

The fixed opponent is Game Exam's `kit/fixed_opponent.js`. The comparison uses the upstream full-precision expected goals from shots. A's leg score is its xG minus B's xG, with the sign reversed when A plays away. Average two home and two away legs per seed, then weight all seven seeds equally. A positive mean wins for A, a negative mean wins for B, and zero draws. Goals and match wins are diagnostics. Scores remain in xG per match. There is no percentage conversion, fitted upstream population rating or combined ranking across the two tasks.

One valid duel entry wins by forfeit against a missing or unloadable entry. Neither a forfeit nor two missing entries produce an xG score. An infrastructure failure never awards a forfeit. A missing, duplicated or failed leg prevents publication of an official result. Only a complete official 28-leg schedule is rankable.

## Isolation and evidence

The launcher uses Game Exam restricted staging, Harbor locks, instruction delivery, GameDocker phase auditing, monitor sealing and separate offline verification. It verifies the collected source against the verifier copy. The live client can only retrieve status, its digest or its current source and submit a new source. A trial-local Unix socket relays these operations over Docker exec streams. The agent has no host socket mount, shared opponent directory or referee network access.

`event.json` and `legs.json` index the event. Each job retains Harbor config, lock, trial results, artifacts, `verifier/resource_limits.json` and `soccer-harbor.json` with the instruction and network evidence. Each formal leg retains `result.json`, validated orders for both seats (`orders-0.csv.gz` and `orders-1.csv.gz`) and `replay.arena.gz`. These are private referee records. The grader checks simulation seconds against ticks, the native final frame and events, score, shot totals, rounded replay xG, source hashes and live swaps. The replay contains submitted code and must stay outside the agent environment.
