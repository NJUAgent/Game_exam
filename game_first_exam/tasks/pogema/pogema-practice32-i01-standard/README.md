# pogema-practice32-i01-standard

| | |
|---|---|
| Benchmark | POGEMA |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: POGEMA has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `pogema` / `grid-agent` |
| Family / instance | `practice32` / seed 0 |
| Oracle | `partial` — Local-search reference policy; random-map calibration in docs/POGEMA_PRACTICE.md. |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |

## Task
Each of 32 roles receives a private local observation. A 600-second practice window precedes an automatic batch of ten independent formal games. The instance seed 0 identifies the batch. Its initial-state commitment binds the private ordered manifest, including each seed, initial-state hash and obstacle-layout hash. Use scripts/pogema_holdouts.py --harbor run to validate the private pool and supply the simulator with its ordered manifest. See docs/POGEMA_PRACTICE.md.

## Difficulty
The policy navigates a 16×16 grid under partially observable congestion and a 64-step native horizon.

## Reference solution
The local search reference policy yields partial credit over the whole batch.

## Verification
The primary score is the mean individual success rate (ISR) over ten formal games. Each game scores the fraction of roles reaching their own goal. Collective success rate (CSR) reports the fraction of games in which all roles arrive. A policy error scores zero for the affected game. Practice games have zero weight. The verifier checks all ten instances, the shared code digest and each arrival ledger.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 1 GiB | 256 | no GPU | 2 GiB |
| `sim` | 1 | 1 GiB | 128 | no GPU | — |
| `policy` | 1 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 1 | 1 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
