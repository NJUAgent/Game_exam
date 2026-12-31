# llm4cardgame-match-doudizhu-landlord-i01-standard

| | |
|---|---|
| Benchmark | LLM4CardGame Match |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: hidden-information evaluation uses an isolated live match) |
| Simulator / robot | `llm4cardgame_match` / `game-agent` |
| Family / instance | `doudizhu-landlord` / seed 0 |
| Oracle | `full` |
| Agent time budget | 14400 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
You control the landlord against two rule-controlled farmers in 500 scheduled DouDizhu hands. A hand ends as soon as the landlord or either farmer has no cards.

## Difficulty
Full native imperfect-information card play over 500 hands. Coding-controller memory and execution differ from direct LLM prompting.

## Reference solution
A generic legal-action program completes the scheduled match for plumbing checks. It is not a strong policy and does not establish a model score.

## Verification
The network-disabled separate verifier checks sealed native hand records, original task binding, completion, native scores and trusted private initialization. See the benchmark README for exact paper comparability boundaries.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 2 GiB | 256 | no GPU | 4 GiB |
| `sim` | 2 | 4 GiB | 128 | no GPU | — |
| verifier (as `main`) | 2 | 2 GiB | no cap | no GPU | 4 GiB |

- GPU: not needed.
