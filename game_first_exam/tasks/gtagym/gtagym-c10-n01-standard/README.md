# gtagym-c10-n01-standard

| | |
|---|---|
| Benchmark | GTAVBench |
| Mode | standard (`game-standard/2.2`) |
| Twin | — (none: GTAVBench has no privileged mode, PROTOCOL §2) |
| Simulator / robot | `gtagym` / `player` |
| Family / instance | `shooting` / seed 1234 |
| Oracle | `full` — Fixed GUI actions checked by the upstream static replay engine at seed 1234. |
| Agent time budget | 10800 s; tokens: protocol default (docs/protocol/running.md "Official runs") |
| Base image | `docker.io/library/node:22.22.2-bookworm@sha256:62e4daa6819762bbd3072af77cc282ab72c631c4aed30dd7980192babaf385b3` |

## Task
Complete the native GTAVBench shooting mission c10-n01 from the initial screenshot.

## Difficulty
Use the first-frame description to select the correct region before firing.

## Reference solution
Fixed GUI actions checked by the upstream static replay engine at seed 1234.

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
