# llm4cardgame-no-limit-holdem-i02-standard

| | |
|---|---|
| Benchmark | LLM4CardGame |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: player-only live hand; privileged access would expose hidden cards) |
| Simulator / robot | `llm4cardgame` / `game-agent` |
| Family / instance | `no-limit-holdem` / seed 45 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Play one native No-Limit Hold'em hand. See the benchmark README for source, version and deviations.

## Difficulty
Imperfect-information card decisions against a uniform-legal opponent.

## Reference solution
The offline reference completes in 1 controlled decisions with native payoff 100.0. It is verifier-side only and is not a strategy-quality result.

## Verification
Separate network-disabled verifier validates trusted sim payoff, native flags, decision counts and instance binding. No agent-authored score is accepted.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
