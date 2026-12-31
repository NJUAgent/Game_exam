# vgc-vs-llm-heldout-i01-standard

| | |
|---|---|
| Benchmark | VGC-Bench |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: no privileged replay twin yet) |
| Simulator / robot | `vgc` / `game-agent` |
| Family / instance | `vs-llm-heldout` / seed 0 |
| Oracle | `partial` — The heuristic in solution/solve.sh exercises legal slot submissions without guaranteeing a winning series. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Select two leads and two reserves per battle. Win one VGC doubles battle against the LLM policy (llm). Teams are drawn from the held-out pool. Win the battle to earn **100 points**. A loss, draw or unfinished battle earns **0 points**. The primary win metric is 1 for a win and 0 otherwise.

Remote opponent inference requires the private backend and a host credential. The separate verifier never calls a model.

## Difficulty
Piloting a doubles team under partial information and stochastic battle mechanics (damage rolls, speed ties), with the opponent policy fixed but its in-battle RNG unseeded.

## Reference solution
The heuristic in solution/solve.sh exercises legal slot submissions without guaranteeing a winning series.

## Verification
The isolated verifier checks the trusted `final.json` (individual battle outcomes and ending steps, win fraction, native return, action count, instance binding). It does not replay the trajectory or run the engine.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `opponent` | 0.25 | 0.125 GiB | 32 | no GPU | — |
| `sim` | 1 | 2 GiB | 256 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.

## Details

### Compatibility and deviations
- Only the native battle environment (poke-env fork + Pokemon Showdown) is reused. The VGC-Bench prompts use a remote model. Training and evaluation tools are excluded.
- The two-player battle is reduced to a single-agent episode by fixing the opponent at construction.
- The Showdown engine PRNG is not seeded from Python; single-battle outcomes are therefore not bit-reproducible. `win` is the primary metric; the framework's `mean_primary_score` (win rate over frozen instances) aggregates a family rather than claiming a single-seed binary score.
- Isolation: the Showdown server and the adapter run inside the `sim` container; the agent reaches the game only through the `server.py` HTTP protocol. Showdown must bind loopback only.
