# messenger-program-i01-standard

| | |
|---|---|
| Benchmark | MESSENGER |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: MESSENGER has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `messenger` / `game-agent` |
| Family / instance | `program` / seed 75001 |
| Oracle | `partial` — The sample is a protocol probe, not a winning policy. |
| Agent time budget | 1500 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-exam-messenger:8b1b767e01cc23cb7b2cb6c184cde2d8c6b7b49a` |

## Task
Submit a controller for 60 unseen Stage Three games of up to 28 moves each.

## Difficulty
One controller must handle a fleeing recipient with one pursuer, then a fleeing message with one or two pursuers. Each group has 20 games with both kinds of decoy.

## Reference solution
The sample exercises the public interface. It does not guarantee a win.

## Verification
The verifier checks the program digest and all required matches before aggregating group scores.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 4 GiB | 256 | no GPU | 2 GiB |
| `worker` | 1 | 2 GiB | 64 | no GPU | — |
| `sim` | 2 | 4 GiB | 256 | no GPU | — |
| verifier (as `main`) | 2 | 4 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
