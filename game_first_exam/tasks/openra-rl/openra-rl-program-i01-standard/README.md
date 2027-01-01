# openra-rl-program-i01-standard

| | |
|---|---|
| Benchmark | OpenRA-RL |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: OpenRA-RL has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `openra_rl` / `game-agent` |
| Family / instance | `program` / seed 9011 |
| Oracle | `partial` — The sample is a protocol probe, not a winning policy. |
| Agent time budget | 1800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-exam-openra-rl:0fa2239e9bb41711adb1094eaf9c97ba72ee7cb6-exam-v3` |

## Task
Submit one Python controller for nine OpenRA matches on Singles.

## Difficulty
One submission faces Turtle, Normal and Rush on the same three seeded starts.

## Reference solution
The oracle deploys the construction vehicle and surrenders to check the interface and native termination.

## Verification
The verifier checks the program digest, native replay map, bots, slots and seed for every match. It averages the three opponent scores. Success means nine wins.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 4 GiB | 256 | no GPU | 2 GiB |
| `worker` | 1 | 2 GiB | 64 | no GPU | — |
| `sim` | 2 | 4 GiB | 256 | no GPU | — |
| verifier (as `main`) | 2 | 4 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
