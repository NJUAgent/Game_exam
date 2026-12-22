# vgc-vs-bcsp16-heldout-i01-standard

| | |
|---|---|
| Benchmark | VGC |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: no privileged replay twin yet) |
| Simulator / robot | `vgc` / `game-agent` |
| Family / instance | `vs-bcsp16-heldout` / seed 0 |
| Oracle | `partial` — The heuristic in solution/solve.sh exercises legal slot submissions without guaranteeing a winning series. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Win at least three of five VGC doubles battles against the 16-team self-play initialized from behavior cloning policy (bcsp16). Teams are drawn from the held-out pool. Each win earns **20 points** out of 100. The primary score is wins divided by five. At least three wins count as success. Unfinished battles contribute zero wins. The next battle starts automatically under the same time limit. Keep playing until `done` is true.

## Difficulty
Piloting a doubles team under partial information and stochastic battle mechanics (damage rolls, speed ties), with the opponent policy fixed but its in-battle RNG unseeded.

## Reference solution
The heuristic in solution/solve.sh exercises legal slot submissions without guaranteeing a winning series.

## Verification
The isolated verifier checks the trusted `final.json` (completed battles, wins, win rate, native return, action count, instance binding). It does not replay the trajectory or run the engine.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 2 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.

## Details

### Compatibility and deviations
- Only the native battle environment (poke-env fork + Pokemon Showdown) is reused. VGC-Bench's RL/BC training, LLM agent, and evaluation tools are not migrated.
- The two-player battle is reduced to a single-agent episode by fixing the opponent at construction.
- The Showdown engine PRNG is not seeded from Python; single-battle outcomes are therefore not bit-reproducible. `win` is the primary metric; the framework's `mean_primary_score` (win rate over frozen instances) aggregates a family rather than claiming a single-seed binary score.
- Isolation: the Showdown server and the adapter run inside the `sim` container; the agent reaches the game only through the `server.py` HTTP protocol. Showdown must bind loopback only.

### Remaining before freeze
- Fill `solution/` with a real winning reference trajectory (oracle); the adapter, action grammar, observation and fingerprint are finalized.
- Resolve the loopback binding: the Showdown server currently listens on `0.0.0.0:7200`; bind it to `127.0.0.1` inside the sim container so the agent cannot reach it over the compose network.
