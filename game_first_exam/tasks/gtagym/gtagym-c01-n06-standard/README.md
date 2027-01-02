# gtagym-c01-n06-standard

| | |
|---|---|
| Benchmark | GTAVBench |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: GTAVBench has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `gtagym` / `player` |
| Family / instance | `outdoor-road` / seed 1292 |
| Oracle | `none` — One public wait action checks connectivity. A completing trajectory has not been established. |
| Agent time budget | 10800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/node:22.22.2-bookworm@sha256:62e4daa6819762bbd3072af77cc282ab72c631c4aed30dd7980192babaf385b3` |

## Task
Complete the native GTAVBench outdoor-road mission c01-n06 from the initial screenshot.

## Difficulty
Choose a route and complete the required vehicle maneuvers in order.

## Reference solution
One public wait action checks connectivity. A completing trajectory has not been established.

## Verification
Only the native success outcome earns 100 points. The verifier checks step counts, terminal flags, the task identity and state fingerprints against the frozen instance.

### Notes
See the [GTAVBench integration](../../../benchmarks/gtagym/README.md) for controls, provenance, CPU rendering and aggregate scoring.

## Resources
Caps per container (PROTOCOL §6).

| Container | CPUs | Memory | Processes | GPU memory | Disk |
|---|---|---|---|---|---|
| `main` (the agent's) | 1 | 2 GiB | 256 | no GPU | 2 GiB |
| `sim` | 10 | 6 GiB | 512 | no GPU | — |
| verifier (as `main`) | 1 | 2 GiB | no cap | no GPU | 2 GiB |

- GPU: not needed.
