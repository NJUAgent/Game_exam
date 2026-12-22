# ptcg-vs-llm-reasoning-i01-standard

| | |
|---|---|
| Benchmark | PTCG |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: PTCG has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `ptcg` / `game-agent` |
| Family / instance | `vs-llm` / seed 4 |
| Oracle | `partial` — The single action in solution/actions.json exercises the client without demonstrating a win. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Win a Pokemon TCG match against the reasoning LLM opponent. The seeded draw selects the two decks independently (seed 4). Only the scored match counts. The limit is 1000 agent decisions. A native Player 1 win scores 1 (100 points), otherwise 0.

## Difficulty
Basic turn-by-turn card play.

## Reference solution
The offline reference is a smoke placeholder (a single action); it verifies reachability of the protocol, not optimality or model ability. A winning oracle trajectory is pending.

## Verification
The isolated verifier checks trusted simulator outcomes, native return, win flag, action count and instance binding. It does not replay the trajectory. The fingerprint covers the frozen decks and seed, not the engine's internal card-shuffle randomness. The audit video is a text transcript, not an added agent observation.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
