# codingame-three-olymbits-standard

| | |
|---|---|
| Benchmark | CodinGame |
| Mode | standard (`game-submission/1.0`) |
| Twin | — (none: CodinGame has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `codingame` / `game-agent` |
| Family / instance | `olymbits` / seed 20261202 |
| Oracle | `full` |
| Agent time budget | 600 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `local/codingame-olymbits:6529670efc934954125a75a223885e13ad6cc0ba` |

## Task
Practise and submit a policy for Summer Challenge 2024 · Olymbits in the three-agent suite.

## Difficulty
Implement a persistent decision loop within native reply deadlines.

## Reference solution
The reference completes public practice and saves a standalone program.

## Verification
The offline verifier checks the frozen submission against practice evidence and the author snapshot.
The arena scores the scheduled games separately.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 1.5 GiB | 128 | no GPU | 2 GiB |
| `sim` | 2 | 1 GiB | 128 | no GPU | — |
| verifier (as `main`) | 2 | 1.5 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
