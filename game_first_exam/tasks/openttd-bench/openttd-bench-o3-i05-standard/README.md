# openttd-bench-o3-i05-standard

| | |
|---|---|
| Benchmark | OpenTTD-Bench |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: OpenTTD-Bench has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `openttd_bench` / `game-agent` |
| Family / instance | `O3` / seed 2015 |
| Oracle | `partial` — The sample is a protocol probe, not a winning policy. |
| Agent time budget | 2400 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-exam-openttd:866ac7696a138ee242891e9659b4bb49318902a2` |

## Task
Operate a railway in OpenTTD.

## Difficulty
Run passenger or freight trains for ten game years against three RailwAI opponents. This group uses more widely spaced towns and carries 45% of the exam score. Earn up to 60 points for cumulative operating profit and 40 for strictly outranking competitors.

## Reference solution
The sample exercises the public interface. It does not guarantee a win.

## Verification
The verifier checks the completed simulation and runs the upstream grader on the final accounts.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 2 | 2 GiB | 256 | no GPU | 2 GiB |
| `sim` | 2 | 4 GiB | 256 | no GPU | — |
| verifier (as `main`) | 2 | 2 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
