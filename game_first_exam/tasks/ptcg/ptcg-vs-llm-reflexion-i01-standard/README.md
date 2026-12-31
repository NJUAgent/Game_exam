# ptcg-vs-llm-reflexion-i01-standard

| | |
|---|---|
| Benchmark | PTCG-Bench |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: PTCG has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `ptcg` / `game-agent` |
| Family / instance | `vs-llm` / seed 8 |
| Oracle | `partial` — The first legal action policy exercises the client without guaranteeing a victory. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Win a Pokemon TCG match against the reflexion LLM opponent. The seeded draw selects the two decks independently (seed 8). Only the scored match counts. The limit is 1000 agent decisions. A native Player 1 win scores 1 (100 points), otherwise 0.

Remote opponent inference requires the private backend and a host credential. The separate verifier never calls a model.

## Difficulty
Basic turn-by-turn card play.

## Reference solution
The reference program selects legal index 0 until the episode ends. It exercises the protocol without guaranteeing victory.

## Verification
The isolated verifier checks trusted simulator outcomes, native return, win flag, action count and instance binding. It does not replay the trajectory. The fingerprint covers the frozen decks and seed, not the engine's internal card-shuffle randomness. The audit video is a text transcript, not an added agent observation.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `opponent` | 0.25 | 0.125 GiB | 32 | no GPU | — |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
