# openttd-bench-o1-i02-standard

| | |
|---|---|
| Benchmark | OpenTTD-Bench |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: OpenTTD-Bench has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `openttd_bench` / `game-agent` |
| Family / instance | `O1` / seed 101 |
| Oracle | `partial` — The sample is a protocol probe, not a winning policy. |
| Agent time budget | 1200 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `game-exam-openttd:866ac7696a138ee242891e9659b4bb49318902a2` |

## Task
Operate a railway in OpenTTD.

## Difficulty
Run a passenger railway for two game years. All accepted passenger deliveries count toward the 3,000-passenger target. The three independent runs share one map and together carry 10% of the exam score.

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
